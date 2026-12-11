import httpx
from sqlalchemy import select

from app.db.models_db import Board, Job
from app.ingest import hn_ingest
from app.ingest.crawl_ingest import retire_dropped
from app.ingest.hn_ingest import headline, parse
from app.ingest.run_hn import crawl_hn

POST = (
    "Acme Robotics | Senior Backend Engineer | Austin, TX or REMOTE (US) | $150k-$190k | https://acme.dev"
    "<p>We build robot fleets in Python and Go.<p>Email jobs@acme.dev"
)


def comment(n, text=POST, **kw):
    return {"id": n, "by": "someone", "time": 1796000000 + n, "text": text, "parent": 1} | kw


def test_a_post_becomes_company_role_and_location():
    key, company, posting = parse(comment(42))
    assert (key, company) == ("hn:acme-robotics", "Acme Robotics")
    assert posting.title == "Senior Backend Engineer"
    assert posting.location == "Austin, TX or REMOTE (US)"
    assert posting.url.endswith("item?id=42") and "robot fleets" in posting.description


def test_posts_without_a_role_are_skipped():
    assert parse(comment(1, text="Acme | We are hiring lots of people! <p>details")) is None
    assert parse(comment(2, text="Just a question about the thread")) is None


def test_html_entities_in_the_headline_are_decoded():
    assert headline("Smith &amp; Co | Platform Engineer | ONSITE<p>x") == [
        "Smith & Co",
        "Platform Engineer",
        "ONSITE",
    ]


def hn(items: dict):
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/v0/").removesuffix(".json")
        return httpx.Response(200, json=items.get(path)) if path in items else httpx.Response(404)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def site(posts: list[dict]) -> dict:
    items = {"user/whoishiring": {"submitted": [3, 2, 1]}}
    items |= {"item/3": {"id": 3, "title": "Ask HN: Who wants to be hired? (December 2026)", "kids": []}}
    items |= {
        "item/2": {
            "id": 2,
            "title": "Ask HN: Who is hiring? (December 2026)",
            "kids": [p["id"] for p in posts],
        }
    }
    items |= {"item/1": {"id": 1, "title": "Ask HN: Who is hiring? (November 2026)", "kids": []}}
    return items | {f"item/{p['id']}": p for p in posts}


async def test_the_crawl_saves_posts_per_company_and_closes_gone_ones(session, monkeypatch):
    other = comment(11, text="Beta | Frontend Developer | Remote<p>React")
    async with hn(site([comment(10), other, comment(12, deleted=True)])) as client:
        assert await crawl_hn(client, session) == (2, 0)
    names = dict((await session.execute(select(Board.slug, Board.name).where(Board.slug.like("hn:%")))).all())
    assert names == {"hn:acme-robotics": "Acme Robotics", "hn:beta": "Beta"}
    async with hn(site([other])) as client:
        assert await crawl_hn(client, session) == (0, 1)
    closed = await session.scalar(select(Job.closed_at).where(Job.external_id == "10"))
    assert closed is not None


async def test_the_board_sweep_leaves_hacker_news_jobs_alone(session):
    async with hn(site([comment(20)])) as client:
        await crawl_hn(client, session)
    await retire_dropped(session, ["stripe"])
    assert await session.scalar(select(Job.closed_at).where(Job.external_id == "20")) is None


async def test_an_hn_outage_is_logged_not_fatal(session):
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(503))) as client:
        assert await crawl_hn(client, session) == (0, 0)


def test_only_hiring_threads_count():
    assert hn_ingest.THREAD_TITLE.match("Ask HN: Who is hiring? (December 2026)")
    assert not hn_ingest.THREAD_TITLE.match("Ask HN: Who wants to be hired? (December 2026)")
