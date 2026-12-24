from sqlalchemy import select

from app.db.models_db import Job, MatchScore, SeenJob
from tests.test_resumes import _user
from tests.test_two_resumes import h, up


async def test_preview_is_private_and_read_only(client, session):
    me, other = await _user(session), await _user(session)
    for title in ("Systems Administrator", "Backend Engineer"):
        session.add(Job(title=title, board="demo", skills=["Linux", "Python"], requirements=["Linux Python"]))
    await session.flush()
    cv = (await up(client, me, "Linux and Python developer")).json()
    path = f"/resumes/{cv['id']}/compare"
    assert (await client.get(path + "?target=admin", headers=h(other))).status_code == 404
    assert (await client.get(path + "?target=invalid", headers=h(me))).status_code == 422
    query = select(MatchScore.job_id, MatchScore.score).where(MatchScore.resume_id == cv["id"])
    before = (await session.execute(query)).all()
    result = await client.get(path + "?target=admin", headers=h(me))
    assert result.status_code == 200, result.text
    assert [r["title"] for r in result.json()["current"]] == ["Backend Engineer"]
    assert [r["title"] for r in result.json()["preview"]] == ["Systems Administrator"]
    assert (await session.execute(query)).all() == before
    assert not await session.scalar(select(SeenJob.job_id).where(SeenJob.user_id == me))


async def test_target_survives_replacement_without_changing_other_resume(client, session):
    me = await _user(session)
    cv = (await up(client, me, "Linux Python", "A")).json()
    await up(client, me, "Python", "B")
    path = f"/resumes/{cv['id']}"
    await client.patch(
        path, headers=h(me), json={"own": {"exclude_titles": ["intern"], "years_experience": 2}}
    )
    result = await client.patch(path, headers=h(me), json={"own": {"occupation": "admin"}})
    assert result.json()["own"]["years_experience"] == 2
    assert result.json()["own"]["exclude_titles"] == ["intern"]
    replacement = (await up(client, me, "Linux", replace=cv["id"])).json()
    assert replacement["own"]["occupation"] == "admin"
    listed = (await client.get("/resumes", headers=h(me))).json()
    assert next(r for r in listed if r["name"] == "B")["own"]["occupation"] is None
