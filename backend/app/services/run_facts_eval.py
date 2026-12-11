import asyncio
import json
import os
import time
from pathlib import Path

import httpx

from app.services.facts_services import JobFacts, extract, invented

EVALS = Path(__file__).resolve().parents[2] / "evals"


def right(got, want) -> bool:
    if isinstance(want, dict):
        return want["has"] in got
    return got in want if isinstance(want, list) else got == want


def score(facts: JobFacts, expect: dict) -> list[tuple[str, bool, object]]:
    return [
        (field, right(getattr(facts, field), want), getattr(facts, field)) for field, want in expect.items()
    ]


async def run_case(client: httpx.AsyncClient, url: str, model: str, case: dict) -> tuple[int, int, int]:
    posting = (EVALS / "postings" / f"{case['name']}.md").read_text()
    start = time.monotonic()
    facts = await extract(client, url, model, posting)
    checks, fake = score(facts, case["expect"]), invented(facts, posting)
    print(f"\n{case['name']}  ({time.monotonic() - start:.1f}s)")
    for field, ok, got in checks:
        print(f"  {'✓' if ok else '✗'} {field}: {got!r}")
    for quote in fake:
        print(f"  ✗ invented quote: {quote!r}")
    return sum(ok for _, ok, _ in checks), len(checks), len(fake)


async def main() -> None:
    url, model = (
        os.environ.get("OLLAMA_URL", "http://localhost:11434"),
        os.environ.get("OLLAMA_MODEL", "qwen3:8b"),
    )
    cases = json.loads((EVALS / "facts_cases.json").read_text())
    async with httpx.AsyncClient(timeout=300) as client:
        results = [await run_case(client, url, model, case) for case in cases]
    right_, total, fake = (sum(r[i] for r in results) for i in range(3))
    print(f"\n{model}: {right_}/{total} fields right, {fake} invented quotes")


if __name__ == "__main__":
    asyncio.run(main())
