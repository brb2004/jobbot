import json
from dataclasses import replace

from app.services.matching_v2_services import JobSignals, rank, tier_v2
from app.services.occupations_services import eligible_title, family
from tools.compare_matching import FIXTURE, compare, groups

MINE = {"Python", "Docker", "SQL", "React", "TypeScript"}
BASE = JobSignals("Backend Engineer", groups({"Python", "SQL", "Docker"}))


def score(**changes):
    return rank(replace(BASE, **changes), MINE, "backend", 0)


def test_admin_defaults_respect_overrides():
    title = "Systems Administrator"
    assert eligible_title(title, "admin", [], [])
    assert not eligible_title(title, "admin", [], ["administrator"])
    assert not eligible_title(title, "admin", ["backend"], [])
    assert not eligible_title(title, "backend", [], [])


def test_occupation_beats_keyword_overlap():
    assert tier_v2(score(title="Talent Engineer").score) == "Hidden"
    assert score().score > score(title="Full Stack Engineer").score
    assert family("Backend Engineer - Infrastructure") == "backend"


def test_optional_alternatives():
    either = (frozenset({"Python", "Go"}),)
    assert score(required=either).coverage == 1
    assert score(required=groups({"Python", "Go"})).coverage == 0.5
    assert score(mandatory=either)
    assert score(mandatory=groups({"Python", "Go"})) is None


def test_experience():
    assert score(years=4) is None
    assert score(years=5, soft=True).score < 0.65
    assert score(years=3).score < score(years=2).score < score(years=0).score


def test_unknown_is_not_failure():
    assert score().score == 1
    assert score(preferred=groups({"AWS"})).score < score().score
    assert score(required=()) is None


def test_core_and_sparse_evidence():
    assert score(core=groups({"Rust"})).score < 0.5
    assert score(required=groups({"Python"})).score < 0.65
    assert score(required=groups({"Python", "Rust", "Kafka", "Go", "Java"})).score < 0.35


def test_partial_target_fit_is_stretch_only():
    req = groups({"Python", "Docker", "Rust", "Go", "C", "C++", "Java", "Ruby"})
    assert tier_v2(score(required=req).score) == "Stretch"
    assert tier_v2(score(required=req, title="Frontend Engineer").score) == "Hidden"


def test_benchmark_repeatable():
    rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
    assert len(rows) == len({r["url"] for r in rows}) == 100
    a = compare(rows, "backend", MINE, 0)
    assert a == compare(rows, "backend", MINE, 0)
    assert a["v1"] == a["titles-only"]
    assert a["v2"] and all(s >= 0.35 for _, s in a["v2"])


def test_no_experience_cannot_be_a_strong_fit_for_two_year_minimum():
    assert tier_v2(score(years=2).score) == "Stretch"
    assert score(years=2, soft=True).score > score(years=2).score
    assert score(title="Senior Backend Engineer", years=1).score < 0.35
    assert score(title="Staff Backend Engineer") is None


def test_new_grad_signal_does_not_override_hard_minimum():
    assert score(title="New Grad Backend Engineer", years=4) is None
    assert score(title="Junior Backend Engineer", years=2).score < 0.5
    assert (
        score(title="Junior Backend Engineer", required=groups({"Python", "SQL", "AWS"})).score
        > score(required=groups({"Python", "SQL", "AWS"})).score
    )


def test_long_stack_requires_all_three_signals():
    stack = groups(
        {
            "Python",
            "REST",
            "SQL",
            "Java",
            "Go",
            "Rust",
            "Ruby",
            "Redis",
            "AWS",
            "Kafka",
            "GCP",
            "Azure",
            "Kotlin",
            "Swift",
        }
    )
    job = replace(BASE, required=stack)
    assert tier_v2(rank(job, MINE | {"REST"}, "backend", 0).score) == "Stretch"
    assert rank(job, MINE | {"AWS"}, "backend", 0).score < 0.35


def test_systems_roles_need_backend_evidence():
    assert score(title="Systems Engineer").score < 0.35
    job = replace(BASE, title="Systems Engineer", required=groups({"Python", "REST", "SQL"}))
    result = rank(job, MINE | {"REST"}, "backend", 0)
    assert 0.35 <= result.score < 0.65
    assert rank(job, MINE | {"REST"}, "admin", 0).score >= 0.35


def test_missing_programming_language_limits_fit():
    req = groups({"Go", "SQL", "Docker", "React"})
    assert score(required=req).score < 0.5
    assert score(required=req + (frozenset({"Python", "Ruby"}),)).score >= 0.65


def test_one_alternative_cannot_supply_three_independent_signals():
    job = JobSignals("Systems Engineer", (frozenset({"Python", "SQL", "REST"}),))
    assert rank(job, MINE | {"REST"}, "backend", 0).score < 0.35
