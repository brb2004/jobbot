from datetime import date
from pathlib import Path

from app.ingest.edgar_ingest import doc_url, filings, index_url, keep, parse

FORM = (Path(__file__).parent / "fixtures" / "form_d.xml").read_bytes()
INDEX = """Form Type   Company Name                                                  CIK         Date Filed  File Name
---------------------------------------------------------------------------------------------------------------------------------------------
D                 Acme Robotics, Inc.                                           1999999     20261211    edgar/data/1999999/0001999999-26-000001.txt
D/A               Acme Robotics, Inc.                                           1999999     20261211    edgar/data/1999999/0001999999-26-000002.txt
10-K              Big Public Co                                                 1000001     20261211    edgar/data/1000001/0001000001-26-000009.txt
"""


def test_the_daily_index_lists_only_new_form_d_filings():
    assert filings(INDEX) == [("1999999", "0001999999-26-000001")]


def test_edgar_urls_follow_the_archive_layout():
    assert index_url(date(2026, 12, 11)).endswith("/daily-index/2026/QTR4/form.20261211.idx")
    assert doc_url("0001999999", "0001999999-26-000001").endswith(
        "/data/1999999/000199999926000001/primary_doc.xml"
    )


def test_a_form_d_gives_the_company_raise_and_industry():
    form = parse(FORM)
    assert (form["company"], form["industry"], form["raised"], form["amendment"]) == (
        "Acme Robotics, Inc.", "Other Technology", 4_200_000, False,
    )  # fmt: skip


def test_only_real_tech_raises_are_kept():
    form = parse(FORM)
    assert keep(form)
    assert not keep(form | {"industry": "Pooled Investment Fund"})
    assert not keep(form | {"raised": 100_000})
    assert not keep(form | {"amendment": True})


def test_entities_in_a_filing_are_never_expanded():
    hostile = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e SYSTEM "file:///etc/passwd">]><edgarSubmission><primaryIssuer><entityName>&e;</entityName></primaryIssuer></edgarSubmission>'
    assert "root" not in (parse(hostile)["company"] or "")
