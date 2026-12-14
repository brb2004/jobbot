from sqlalchemy import select

from app.core.security_core import create_access_token
from app.db.models_db import Board, Job, MatchScore, Resume, Startup
from app.services.contact_services import contact_email
from app.services.digest_services import matches_for
from app.services.matching_services import match_all
from tests.conftest import user_row


async def _matched(session):
    user = user_row()
    jobs = {
        "big": Job(title="Backend Engineer", board="bigco", skills=["Python"]),
        "yc": Job(title="Backend Engineer", board="ashby:clera", skills=["Python"]),
        "hn": Job(title="Platform Engineer", board="hn:acme", skills=["Python"]),
    }
    session.add_all([user, *jobs.values(), Resume(user=user, skills=["Python"]), Board(slug="ashby:clera", name="Clera"),
                     Startup(board="ashby:clera", name="Clera", batch="W24", team_size=12, one_liner="AI recruiting")])  # fmt: skip
    await session.flush()
    await match_all(session, k=1)
    return user, jobs


async def test_many_strong_startup_jobs_do_not_crowd_out_normal_matches(session):
    user = user_row()
    weak = Job(title="Data Engineer", board="bigco", skills=["Python", "Spark", "Airflow"])
    strong = [Job(title="Backend Engineer", board=f"hn:co{i}", skills=["Python"]) for i in range(30)]
    session.add_all([user, weak, *strong, Resume(user=user, skills=["Python"])])
    await session.flush()
    await match_all(session, k=1)
    scored = set((await session.scalars(select(MatchScore.job_id))).all())
    assert weak.id in scored
    assert len(scored & {j.id for j in strong}) >= 20


async def test_the_normal_list_and_the_digest_leave_startups_out(client, session):
    user, jobs = await _matched(session)
    await session.commit()
    r = await client.get(
        "/dashboard", headers={"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    )
    assert [m["job_id"] for m in r.json()] == [str(jobs["big"].id)]
    assert [m.job_id for m in await matches_for(session, user.id)] == [jobs["big"].id]


async def test_the_startups_list_shows_yc_and_hn_jobs_with_company_facts(client, session):
    user, jobs = await _matched(session)
    await session.commit()
    r = await client.get(
        "/dashboard/startups", headers={"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    )
    found = {m["job_id"]: m for m in r.json()}
    assert set(found) == {str(jobs["yc"].id), str(jobs["hn"].id)}
    yc, hn = found[str(jobs["yc"].id)], found[str(jobs["hn"].id)]
    assert (yc["source"], yc["batch"], yc["team_size"], yc["one_liner"]) == ("yc", "W24", 12, "AI recruiting")
    assert (hn["source"], hn["batch"]) == ("hn", None)
    assert "board" not in yc


def test_contact_emails_are_found_plain_or_spelled_out():
    assert contact_email("Apply: jobs@acme.io or see site") == "jobs@acme.io"
    assert contact_email("email hiring [at] acme [dot] com") == "hiring@acme.com"
    assert contact_email("ping me (at) tinyco (dot) dev.") == "me@tinyco.dev"
    assert contact_email("noreply@acme.io only") is None
    assert contact_email(None) is None


async def test_startup_rows_carry_the_yc_page_and_the_hn_contact(client, session):
    user = user_row()
    yc = Job(
        title="Backend Engineer", board="ashby:clera", skills=["Python"], description="mail jobs@clera.ai"
    )
    hn = Job(
        title="Backend Engineer", board="hn:acme", skills=["Python"], description="Email founder [at] acme.io"
    )
    session.add_all([user, yc, hn, Resume(user=user, skills=["Python"]),
                     Startup(board="ashby:clera", name="Clera", yc_slug="clera")])  # fmt: skip
    await session.flush()
    await match_all(session, k=1)
    await session.commit()
    r = await client.get(
        "/dashboard/startups", headers={"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    )
    found = {m["job_id"]: m for m in r.json()}
    assert (found[str(yc.id)]["yc_slug"], found[str(yc.id)]["contact_email"]) == ("clera", None)
    assert found[str(hn.id)]["contact_email"] == "founder@acme.io"
    assert "description" not in found[str(hn.id)]
