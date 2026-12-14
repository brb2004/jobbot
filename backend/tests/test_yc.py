import httpx
from sqlalchemy import select

from app.db.models_db import Board, Startup
from app.ingest.run_yc import tag
from app.ingest.yc_ingest import domain_stem, link, short_batch

CLERA = {"name": "Clera", "slug": "clera", "website": "https://www.getclera.com", "one_liner": "AI recruiting",
         "team_size": 12, "batch": "Winter 2024", "status": "Active"}  # fmt: skip
GIANT = CLERA | {"name": "Stripe", "slug": "stripe", "website": "https://stripe.com", "team_size": 8000}
GONE = CLERA | {"name": "Oldco", "slug": "oldco", "website": "https://oldco.com", "status": "Inactive"}


def test_long_batch_names_become_yc_codes():
    assert [short_batch(b) for b in ("Winter 2024", "Summer 2021", "Fall 2025", "S19", None)] == [
        "W24", "S21", "F25", "S19", None,
    ]  # fmt: skip


def test_the_domain_stem_drops_www_and_the_suffix():
    assert domain_stem("https://www.getclera.com") == "getclera"
    assert domain_stem("acme.ai") == "acme"


def test_boards_match_yc_companies_by_slug_name_or_domain():
    boards = [
        ("ashby:Clera", None, 2),
        ("getclera", None, 1),
        ("lever:x", "CLERA", 0),
        ("unknown", "Nobody", 1),
    ]
    assert [r["board"] for r in link([CLERA], boards)] == ["ashby:Clera", "getclera", "lever:x"]
    assert link([CLERA], boards)[0] == {
        "board": "ashby:Clera", "name": "Clera", "batch": "W24", "team_size": 12,
        "one_liner": "AI recruiting", "yc_slug": "clera",
    }  # fmt: skip


def test_big_and_inactive_yc_companies_are_not_startups():
    assert link([GIANT, GONE], [("stripe", None, 1), ("oldco", None, 1)]) == []


async def test_tagging_replaces_last_weeks_startups(session):
    session.add_all([Board(slug="ashby:clera", name="Clera"), Startup(board="old", name="Old")])
    await session.flush()
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=[CLERA])))
    assert await tag(client, session) == (1, 1)
    assert (await session.scalars(select(Startup.board))).all() == ["ashby:clera"]


async def test_a_failed_download_keeps_the_startups_we_had(session):
    session.add(Startup(board="ashby:clera", name="Clera"))
    await session.flush()
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    assert await tag(client, session) == (0, None)
    assert (await session.scalars(select(Startup.board))).all() == ["ashby:clera"]


def test_a_big_company_sharing_a_tiny_yc_startups_name_is_not_tagged():
    tiny = CLERA | {"name": "Render", "slug": "render", "website": "https://getrender.ai", "team_size": 4}
    assert link([tiny], [("render", "Render", 40)]) == []
    assert [r["board"] for r in link([tiny], [("render", "Render", 3)])] == ["render"]
