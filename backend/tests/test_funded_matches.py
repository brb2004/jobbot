from datetime import UTC, date, datetime, timedelta

from app.core.security_core import create_access_token
from app.db.models_db import Board, Funding, Job, Resume, Startup
from app.services.matching_services import match_all
from tests.conftest import user_row

RECENT = (datetime.now(UTC) - timedelta(days=20)).date()


async def _setup(session, filed_on: date = RECENT):
    user = user_row()
    jobs = {
        "normal": Job(title="Backend Engineer", board="bigco", skills=["Python"]),
        "funded": Job(title="Backend Engineer", board="ashby:acme", skills=["Python"]),
        "yc": Job(title="Backend Engineer", board="ashby:clera", skills=["Python"]),
    }
    session.add_all([
        user, *jobs.values(), Resume(user=user, skills=["Python"]), Board(slug="ashby:acme", name="Acme Robotics"),
        Startup(board="ashby:clera", name="Clera"),
        Funding(accession="0001-26-1", cik="0001999999", company="Acme Robotics, Inc.", raised=4_200_000,
                filed_on=filed_on, board="ashby:acme"),
        Funding(accession="0001-26-2", cik="1", company="Clera", raised=9_000_000, filed_on=filed_on,
                board="ashby:clera"),
    ])  # fmt: skip
    await session.flush()
    await match_all(session, k=1)
    await session.commit()
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}, jobs


async def test_freshly_funded_jobs_get_their_own_list_with_the_raise(client, session):
    auth, jobs = await _setup(session)
    found = (await client.get("/dashboard/funded", headers=auth)).json()
    assert [m["job_id"] for m in found] == [str(jobs["funded"].id)]
    assert (found[0]["raised"], found[0]["filed_on"]) == (4_200_000, str(RECENT))
    assert found[0]["filing_url"] == "https://www.sec.gov/Archives/edgar/data/1999999/0001261/"
    assert "cik" not in found[0]


async def test_funded_jobs_stay_out_of_matches_and_yc_jobs_stay_on_the_yc_list(client, session):
    auth, jobs = await _setup(session)
    assert [m["job_id"] for m in (await client.get("/dashboard", headers=auth)).json()] == [
        str(jobs["normal"].id)
    ]
    assert [m["job_id"] for m in (await client.get("/dashboard/startups", headers=auth)).json()] == [
        str(jobs["yc"].id)
    ]


async def test_a_raise_from_last_year_is_no_longer_just_funded(client, session):
    auth, jobs = await _setup(session, filed_on=(datetime.now(UTC) - timedelta(days=400)).date())
    assert (await client.get("/dashboard/funded", headers=auth)).json() == []
    found = {m["job_id"] for m in (await client.get("/dashboard", headers=auth)).json()}
    assert str(jobs["funded"].id) in found
