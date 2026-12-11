from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select

from app.core.security_core import create_access_token
from app.db.models_db import Issue, Resume, User
from app.ingest import github_ingest, run_issues
from app.ingest.github_ingest import row, search_query
from app.services.issues_services import fit, readable
from app.services.skills_services import default_tagger

NOW = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    waits = []

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr(github_ingest.asyncio, "sleep", sleep)
    return waits


def node(
    n=1, stars=500, pushed_days=3, archived=False, language="Python", title="Add a --json flag to the CLI"
):
    return {
        "databaseId": n, "number": n, "title": title, "url": f"https://github.com/o/r/issues/{n}",
        "updatedAt": "2026-11-28T10:00:00Z", "comments": {"totalCount": 2},
        "labels": {"nodes": [{"name": "good first issue"}]},
        "repository": {
            "nameWithOwner": "o/r", "stargazerCount": stars, "isArchived": archived,
            "pushedAt": (NOW - timedelta(days=pushed_days)).isoformat(),
            "primaryLanguage": {"name": language} if language else None,
            "repositoryTopics": {"nodes": [{"topic": {"name": "fastapi"}}]},
        },
    }  # fmt: skip


def test_a_healthy_issue_becomes_a_row_tagged_with_its_skills():
    r = row(node(), default_tagger(), NOW)
    assert r["repo"] == "o/r" and r["core"] == ["Python"]
    assert {"Python", "FastAPI"} <= set(r["skills"])


@pytest.mark.parametrize("bad", [{"stars": 3}, {"archived": True}, {"pushed_days": 200}])
def test_quiet_or_abandoned_repos_are_skipped(bad):
    assert row(node(**bad), default_tagger(), NOW) is None


def test_the_search_asks_for_open_unassigned_recent_issues():
    q = search_query("good first issue", "C#", NOW)
    assert 'label:"good first issue"' in q and 'language:"C#"' in q
    assert "no:assignee" in q and "is:open" in q and "updated:>=2026-09-02" in q


def test_an_issue_in_a_language_you_do_not_know_never_fits():
    assert fit({"Rust", "Docker"}, {"Rust"}, {"Python", "Docker"}) is None
    score, have, missing = fit({"Python", "FastAPI", "Docker"}, {"Python"}, {"Python", "Docker"})
    assert (have, missing) == (["Docker", "Python"], ["FastAPI"]) and score == 0.5
    one, two = (
        fit({"Python"}, {"Python"}, {"Python"}),
        fit({"Python", "Docker"}, {"Python"}, {"Python", "Docker"}),
    )
    assert one[0] < two[0]


def github(pages: list[list[dict]], fail_on: str | None = None):
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if fail_on and fail_on in request.content.decode():
            return httpx.Response(502)
        page = pages[min(calls["n"], len(pages) - 1)]
        calls["n"] += 1
        more = calls["n"] < len(pages)
        info = {"hasNextPage": more, "endCursor": "c" if more else None}
        return httpx.Response(200, json={"data": {"search": {"pageInfo": info, "nodes": page}}})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_the_crawl_saves_each_issue_once_across_searches(session, monkeypatch):
    monkeypatch.setattr(github_ingest, "LANGUAGES", ("Python",))
    monkeypatch.setattr(run_issues, "LANGUAGES", ("Python",))
    async with github([[node(1)], [node(2)]]) as client:
        saved, failed = await run_issues.crawl(client, session, NOW)
    assert failed == 0
    assert set((await session.scalars(select(Issue.id))).all()) == {1, 2}
    assert saved == 3


async def test_one_failed_search_is_counted_not_fatal(session, monkeypatch):
    monkeypatch.setattr(run_issues, "LANGUAGES", ("Python", "Rust"))
    async with github([[node(1)]], fail_on="Rust") as client:
        saved, failed = await run_issues.crawl(client, session, NOW)
    assert failed == 2 and saved >= 1


async def test_matches_page_lists_issues_in_your_languages(client, session):
    user = User(id=uuid4(), email=f"{uuid4().hex[:8]}@issues.test", hashed_password="x",
                email_verified_at=NOW)  # fmt: skip
    session.add(user)
    session.add(Resume(user_id=user.id, name="r", skills=["Python", "Docker"]))
    tagger, rows = default_tagger(), [node(1), node(2, language="Rust", title="Fix a Docker build")]
    for r in rows:
        session.add(Issue(**row(r, tagger, NOW)))
    await session.flush()
    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    found = (await client.get("/issues", headers=headers)).json()
    assert [i["id"] for i in found] == [1]
    assert found[0]["have"] == ["Python"] and "FastAPI" in found[0]["missing"]
    assert (await client.get("/issues")).status_code == 401


async def test_a_rate_limit_waits_as_told_then_retries(no_waiting):
    replies = iter(
        [
            httpx.Response(403, headers={"retry-after": "42"}),
            httpx.Response(
                200, json={"data": {"search": {"pageInfo": {"hasNextPage": False}, "nodes": [node(7)]}}}
            ),
        ]
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: next(replies))) as client:
        nodes = await github_ingest.search(client, "q")
    assert [n["databaseId"] for n in nodes] == [7] and 42 in no_waiting


async def test_repeated_failures_stop_the_crawl_early(session, monkeypatch):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(502)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        saved, failed = await run_issues.crawl(client, session, NOW)
    assert saved == 0 and failed == run_issues.GIVE_UP + 1 and len(calls) == run_issues.GIVE_UP


async def test_one_repo_cannot_fill_the_page_and_beginner_issues_rank_first(client, session):
    user = User(
        id=uuid4(), email=f"{uuid4().hex[:8]}@spread.test", hashed_password="x", email_verified_at=NOW
    )
    session.add(user)
    session.add(Resume(user_id=user.id, name="r", skills=["Python"]))
    tagger = default_tagger()
    for n in range(1, 6):
        issue = row(node(n, title="Fix a typo"), tagger, NOW)
        session.add(Issue(**issue | {"labels": ["help wanted"]}))
    other = row(node(9, title="Fix a typo"), tagger, NOW) | {"repo": "small/project", "stars": 140}
    session.add(Issue(**other))
    await session.flush()
    headers = {"Authorization": f"Bearer {create_access_token(str(user.id))}"}
    found = (await client.get("/issues", headers=headers)).json()
    assert found[0]["repo"] == "small/project"
    assert [i["repo"] for i in found].count("o/r") == 2


def test_titles_mostly_in_another_script_are_skipped():
    assert readable("Fix a typo in the README")
    assert readable("Support café and naïve names")
    assert not readable("清理 datetime.utcnow() 并让 CI 覆盖 Python 3.13")
