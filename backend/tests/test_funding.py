from datetime import date
from pathlib import Path

import httpx
from sqlalchemy import select

from app.db.models_db import Board, Funding
from app.ingest.resolve_ingest import candidates, find_board, same_company
from app.ingest.run_funding import ingest_day, resolve
from app.ingest.run_ingest import with_funded

FORM = (Path(__file__).parent / "fixtures" / "form_d.xml").read_bytes()
LINE = "D                 Acme Robotics, Inc.                                           1999999     20261211    edgar/data/1999999/0001999999-26-000001.txt"


def test_board_guesses_drop_legal_suffixes_and_filler_words():
    assert candidates("Acme Robotics, Inc.") == ["acmerobotics", "acme-robotics"]
    assert candidates("Tiny Labs LLC") == ["tinylabs", "tiny-labs", "tiny"]


def test_a_greenhouse_board_must_carry_the_company_name():
    assert same_company("Acme Robotics, Inc.", "Acme Robotics")
    assert not same_company("Acme Robotics, Inc.", "Zeta Health")
    assert same_company("Acme Robotics, Inc.", None)


def _sec(request: httpx.Request) -> httpx.Response:
    if request.url.path.endswith(".idx"):
        return httpx.Response(200, text=LINE + "\n")
    return httpx.Response(200, content=FORM)


async def test_a_day_of_filings_saves_each_tech_raise_once(session):
    client = httpx.AsyncClient(transport=httpx.MockTransport(_sec))
    assert await ingest_day(client, session, date(2026, 12, 11)) == 1
    assert await ingest_day(client, session, date(2026, 12, 11)) == 0
    saved = (await session.scalars(select(Funding))).one()
    assert (saved.company, saved.raised) == ("Acme Robotics, Inc.", 4_200_000)


async def test_a_weekend_with_no_index_saves_nothing(session):
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(404)))
    assert await ingest_day(client, session, date(2026, 12, 12)) == 0


def _ats(request: httpx.Request) -> httpx.Response:
    if request.url.host == "api.ashbyhq.com" and request.url.path.endswith("/acme-robotics"):
        return httpx.Response(
            200, json={"jobs": [{"id": "a1", "title": "Backend Engineer", "isListed": True}]}
        )
    return httpx.Response(404)


async def test_funded_companies_are_linked_to_the_board_that_has_their_jobs(session, monkeypatch):
    monkeypatch.setattr("app.ingest.resolve_ingest.PAUSE", 0)
    client = httpx.AsyncClient(transport=httpx.MockTransport(_ats))
    assert await find_board(client, "Acme Robotics, Inc.") == "ashby:acme-robotics"
    session.add(Funding(accession="a-1", cik="1", company="Acme Robotics, Inc.", filed_on=date(2026, 12, 11)))
    await session.flush()
    assert await resolve(client, session) == 1
    assert (await session.get(Board, "ashby:acme-robotics")).name == "Acme Robotics, Inc."
    assert await resolve(client, session) == 0


async def test_the_full_crawl_adds_boards_found_through_funding(session):
    session.add_all([
        Funding(accession="a-2", cik="1", company="Acme", filed_on=date.today(), board="ashby:acme"),
        Funding(accession="a-3", cik="2", company="Old", filed_on=date(2020, 1, 1), board="oldco"),
    ])  # fmt: skip
    await session.flush()
    assert await with_funded(session, ["stripe", "ashby:acme"]) == ["stripe", "ashby:acme"]
    assert await with_funded(session, ["stripe"]) == ["stripe", "ashby:acme"]
