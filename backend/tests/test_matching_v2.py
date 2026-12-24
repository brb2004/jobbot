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
