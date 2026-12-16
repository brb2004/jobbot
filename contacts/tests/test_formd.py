from pathlib import Path

import httpx
from sqlalchemy import select

from app.db.models_db import Company, Person
from app.ingest.formd_ingest import doc_url, filing_url, people
from app.ingest.run_formd import read_all

FORM = (Path(__file__).parent / "fixtures" / "form_d.xml").read_bytes()


def test_officers_come_with_their_title_or_relationship():
    assert people(FORM) == [
        {"name": "Jane Doe", "role": "CEO"},
        {"name": "Sam Lee", "role": "Executive Officer"},
    ]


def test_shouted_names_are_written_normally():
    loud = FORM.replace(b"<firstName>Jane</firstName>", b"<firstName>JANE</firstName>").replace(
        b"Doe<", b"DOE<"
    )
    assert people(loud)[0]["name"] == "Jane Doe"


def test_filing_links_point_at_the_sec_archive():
    assert (
        filing_url("0001999999", "0001999999-26-000001")
        == "https://www.sec.gov/Archives/edgar/data/1999999/000199999926000001/"
    )
    assert doc_url("1999999", "0001999999-26-000001").endswith("/primary_doc.xml")


async def test_each_new_filing_is_read_once_and_people_keep_their_source(session, monkeypatch):
    monkeypatch.setattr("app.ingest.run_formd.PAUSE", 0)
    session.add(
        Company(
            key="ashby:acme",
            name="Acme",
            cik="1999999",
            accession="0001999999-26-000001",
        )
    )
    await session.flush()
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=FORM)))
    assert await read_all(client, session) == (2, 0)
    assert await read_all(client, session) == (0, 0)
    found = (await session.scalars(select(Person).order_by(Person.id))).all()
    assert [(p.name, p.source) for p in found] == [
        ("Jane Doe", "sec_form_d"),
        ("Sam Lee", "sec_form_d"),
    ]
    assert found[0].source_url.endswith("/000199999926000001/")


async def test_one_broken_filing_does_not_stop_the_rest(session, monkeypatch):
    monkeypatch.setattr("app.ingest.run_formd.PAUSE", 0)
    session.add_all([
        Company(key="bad", name="Bad", cik="1", accession="0000000001-26-000001"),
        Company(key="good", name="Good", cik="2", accession="0000000002-26-000001"),
    ])  # fmt: skip
    await session.commit()

    def answer(r: httpx.Request) -> httpx.Response:
        return httpx.Response(500) if "/1/" in r.url.path else httpx.Response(200, content=FORM)

    assert await read_all(httpx.AsyncClient(transport=httpx.MockTransport(answer)), session) == (2, 1)
