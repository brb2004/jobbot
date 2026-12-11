from types import SimpleNamespace
from uuid import uuid4

import httpx
from sqlalchemy import select

from app.db.models_db import Job, JobFact, MatchScore, Resume, User
from app.services import run_facts
from app.services.facts_services import JobFacts
from app.services.job_index_services import build_job_index
from app.services.requirements_services import years_note


def job_row(**kw):
    base = dict(id=uuid4(), board="acme", title="Software Engineer", location="Remote", skills=["Python"],
                requirements=[], salary_min=None, salary_currency=None, degree=None)  # fmt: skip
    return SimpleNamespace(**(base | kw))


def fact(**kw):
    base = dict(
        min_years=None, level="unknown", degree_required=False, workplace="unknown", remote_countries=[]
    )
    return SimpleNamespace(**(base | kw))


def test_stated_facts_beat_the_rules_and_levels_fill_gaps():
    stated, level, none = job_row(requirements=["1+ years"]), job_row(), job_row()
    idx = build_job_index(
        [stated, level, none], facts={stated.id: fact(min_years=5), level.id: fact(level="senior")}
    )
    assert (idx.years[stated.id], idx.years_src[stated.id]) == (5, "facts")
    assert (idx.years[level.id], idx.years_src[level.id]) == (5, "facts_level")
    assert idx.years[none.id] is None
    assert years_note({"years_asked": 0, "years_source": "facts_level"}) == "entry-level role"


def test_facts_fix_hybrid_and_remote_country():
    ramp = job_row(location="Remote - New York, NY (HQ); Remote - San Francisco, CA")
    noida = job_row(location="Remote")
    idx = build_job_index(
        [ramp, noida],
        facts={
            ramp.id: fact(workplace="hybrid"),
            noida.id: fact(workplace="remote", remote_countries=["IN"]),
        },
    )
    where = {j.id: j.location for j in idx.jobs}
    assert where[ramp.id] == "New York, NY (HQ); San Francisco, CA"
    assert where[noida.id] == "Remote - India"


def test_a_required_degree_from_facts_counts():
    j = job_row()
    assert build_job_index([j], facts={j.id: fact(degree_required=True)}).degree[j.id] == 2


def test_silly_answers_are_cleaned():
    facts = JobFacts(min_years=99, remote_countries=["us", "United States", " gb "])
    assert facts.min_years is None and facts.remote_countries == ["GB", "US"]


async def test_the_nightly_reader_reads_matched_jobs_once(session):
    user = User(id=uuid4(), email=f"{uuid4().hex[:8]}@facts.test", hashed_password="x")
    resume = Resume(id=uuid4(), user_id=user.id, name="r", skills=["Python"])
    job = Job(
        id=uuid4(),
        board="acme",
        external_id="1",
        title="Backend Engineer",
        description="Three years of Python.",
    )
    session.add_all([user, resume, job])
    await session.flush()
    session.add(MatchScore(resume_id=resume.id, job_id=job.id, score=0.9, detail={}))
    await session.commit()
    reply = JobFacts(min_years=3, level="mid", evidence=["Three years of Python"]).model_dump_json()
    handler = lambda r: httpx.Response(200, json={"message": {"content": reply}})  # noqa: E731
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        assert await run_facts.read_all(client, session, "http://ollama", "qwen3:8b") == (1, 0)
        assert await run_facts.read_all(client, session, "http://ollama", "qwen3:8b") == (0, 0)
    saved = await session.scalar(select(JobFact).where(JobFact.job_id == job.id))
    assert (saved.min_years, saved.invented, saved.model) == (3, 0, "qwen3:8b")


async def test_an_ollama_outage_stops_after_a_few_tries(session, monkeypatch):
    jobs = [SimpleNamespace(id=uuid4(), title="t", location=None, description="d") for _ in range(10)]

    async def pending(s, limit):
        return jobs

    monkeypatch.setattr(run_facts, "pending", pending)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(503))) as client:
        assert await run_facts.read_all(client, session, "http://ollama", "m") == (0, run_facts.GIVE_UP)
