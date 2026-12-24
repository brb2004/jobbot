"""From backend, run python -m tools.compare_matching [--show]."""

import argparse
import json
from pathlib import Path

from app.services.matching_v2_services import JobSignals, rank, tier_v2
from app.services.occupations_services import eligible_title, family
from app.services.scoring_services import idf_weights, top_matches
from app.services.skills_services import default_tagger
from app.services.title_rules_services import title_ok

FIXTURE = Path(__file__).parent / "fixtures" / "matching_100.jsonl"
PROFILES = {
    "backend": "Python FastAPI PostgreSQL Linux Docker Git SQL React TypeScript REST CI/CD",
    "admin": "Windows Server Active Directory Entra ID PowerShell DHCP DNS Linux Networking Bash Git",
}


def groups(names):
    return tuple(frozenset([s]) for s in sorted(names))


def signals(row):
    core = default_tagger().tag(row["title"])
    options = tuple(map(frozenset, row["options"]))
    core_groups = tuple(g for g in options if g & core)
    single_core = core.difference(*options)
    return JobSignals(
        row["title"],
        groups(set(row["skills"]) | single_core) + options,
        core=groups(single_core) + core_groups,
        preferred=groups(set(row["preferred"]) - core),
        years=row["years"],
    )


def legacy(rows, mine, years, allowed):
    jobs = {i: set(row["skills"]).union(*row["options"]) for i, row in enumerate(rows)}
    results = top_matches(
        mine,
        jobs,
        idf_weights(list(jobs.values())),
        k=len(rows),
        within=allowed,
        job_years={i: r["years"] for i, r in enumerate(rows)},
        user_years=years,
        core={i: default_tagger().tag(r["title"]) for i, r in enumerate(rows)},
    )
    return [(m.job_id, m.score) for m in results]


def compare(rows, target, mine, years):
    old = {i for i, r in enumerate(rows) if title_ok(r["title"], [], ["intern"], False)}
    new = {i for i, r in enumerate(rows) if eligible_title(r["title"], target, [], ["intern"])}
    ranked = []
    for i in sorted(new):
        result = rank(signals(rows[i]), mine, target, years)
        if result and result.score >= 0.35:
            ranked.append((i, result.score))
    return {
        "v1": legacy(rows, mine, years, old),
        "titles-only": legacy(rows, mine, years, new),
        "v2": sorted(ranked, key=lambda item: (-item[1], str(item[0]))),
    }


def show_examples(years):
    tagger = default_tagger()
    mine = tagger.expand(tagger.tag(PROFILES["backend"]))
    for line in FIXTURE.with_name("career_examples.jsonl").read_text().splitlines():
        row = json.loads(line)
        result = rank(signals(row), mine, "backend", years)
        status = "Excluded"
        if result:
            why = ", ".join(result.reasons)
            status = f"{result.score:.3f} {tier_v2(result.score)} {why}".strip()
        print(f"{row['co']} | {status} | {row['url']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--examples", action="store_true", help="Inspect eight additional technical profiles")
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--years", type=int, default=2)
    args = parser.parse_args()
    if args.years < 0:
        parser.error("years must be nonnegative")
    if args.examples:
        show_examples(args.years)
        return
    rows = [json.loads(line) for line in FIXTURE.read_text().splitlines()]
    tagger = default_tagger()
    for target, profile in PROFILES.items():
        mine = tagger.expand(tagger.tag(profile))
        for label, picks in compare(rows, target, mine, args.years).items():
            hit = sum(family(rows[i]["title"]) == target for i, _ in picks[:10])
            print(
                f"{target:8} {label:12} returned={len(picks):2} target in first ten={hit}/{min(10, len(picks))}"
            )
            if args.show:
                for i, score in picks[:10]:
                    print(f"  {score:.3f} {rows[i]['title']} | {rows[i]['co']} | {rows[i]['url']}")


if __name__ == "__main__":
    main()
