import json

import httpx

from app.services.facts_services import JobFacts, extract, invented
from app.services.run_facts_eval import EVALS, right, score


def test_trimmed_or_reformatted_quotes_are_not_invented():
    posting = "Location Type\n\nRemote\n\nWe're looking for a Senior/Staff Offensive Security Software Engineer with"
    facts = JobFacts(
        evidence=["Location Type: Remote", "We're looking for a Senior/Staff Offensive Security..."]
    )
    assert invented(facts, posting) == []
    assert invented(JobFacts(evidence=["We are looking for a Senior"]), posting) == [
        "We are looking for a Senior"
    ]


def test_quotes_not_in_the_posting_are_caught():
    facts = JobFacts(evidence=["5–8 years of experience", "full-stack development and agile"])
    assert invented(facts, "We need 5–8   years of experience in software.") == [
        "full-stack development and agile"
    ]


def test_scoring_handles_exact_any_of_and_contains():
    facts = JobFacts(min_years=5, level="mid", remote_countries=["US", "GB"])
    expect = {"min_years": 5, "level": ["mid", "senior"], "remote_countries": {"has": "GB"}}
    assert all(ok for _, ok, _ in score(facts, expect))
    assert not right("entry", ["mid", "senior"])


async def test_the_model_is_asked_for_json_without_thinking():
    sent = {}

    def handler(request):
        sent.update(json.loads(request.content))
        reply = JobFacts(min_years=3, level="mid").model_dump_json()
        return httpx.Response(200, json={"message": {"content": reply}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        facts = await extract(client, "http://ollama", "qwen3:8b", "Three to five years of experience.")
    assert facts.min_years == 3 and sent["think"] is False and sent["options"]["temperature"] == 0
    assert sent["format"]["properties"]["level"]["enum"][0] == "entry"


def test_every_eval_case_has_a_posting():
    for case in json.loads((EVALS / "facts_cases.json").read_text()):
        assert (EVALS / "postings" / f"{case['name']}.md").exists()
