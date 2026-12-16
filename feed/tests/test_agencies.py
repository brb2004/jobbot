from types import SimpleNamespace

import httpx
from sqlalchemy import select, text

from app.agencies import find
from app.db.models_db import Agency
from app.prospects.crawl_prospects import agency
from app.prospects.search_prospects import agencies_from_search, domain, name_from
from app.prospects.sheet_prospects import COLUMNS, to_csv

SIGNAL = text("INSERT INTO feed_agency_signals VALUES (:board, :company, :open_jobs, :client_posts, :titles)")
BRAVE = {"web": {"results": [
    {"title": "Shield Talent | Cybersecurity Recruiters", "url": "https://www.shieldtalent.com/"},
    {"title": "Top 10 cyber recruiters", "url": "https://clutch.co/hr/cyber"},
    {"title": "Shield Talent again", "url": "https://shieldtalent.com/about"},
]}}  # fmt: skip


def _row(posts, jobs, titles):
    return SimpleNamespace(
        board="talentco", company="TalentCo", open_jobs=jobs, client_posts=posts, titles=titles
    )


def test_a_board_counts_as_a_security_agency_when_it_posts_for_clients_and_hires_security():
    assert agency(_row(6, 10, ["SOC Analyst", "Account Manager"]), "security")["niche_roles"] == 1
    assert agency(_row(1, 2, ["SOC Analyst"]), "security") is None
    assert agency(_row(3, 40, ["SOC Analyst"]), "security") is None
    assert agency(_row(6, 10, ["Account Manager"]), "security") is None


def test_directories_and_job_sites_are_not_agencies():
    assert domain("https://www.shieldtalent.com/x") == "shieldtalent.com"
    assert domain("https://clutch.co/hr") is None and domain("https://www.linkedin.com/company/x") is None
    assert name_from("Shield Talent | Cybersecurity Recruiters", "shieldtalent.com") == "Shield Talent"


async def test_search_results_become_one_agency_per_website(monkeypatch):
    monkeypatch.setattr("app.prospects.search_prospects.PAUSE", 0)
    monkeypatch.setattr("app.prospects.search_prospects.CITIES", ("",))
    seen = []

    def answer(r: httpx.Request) -> httpx.Response:
        seen.append(r.headers.get("x-subscription-token"))
        return httpx.Response(200, json=BRAVE)

    found = await agencies_from_search(
        httpx.AsyncClient(transport=httpx.MockTransport(answer)), "k", "security"
    )
    assert list(found) == ["shieldtalent.com"] and found["shieldtalent.com"]["name"] == "Shield Talent"
    assert set(seen) == {"k"}


async def test_finding_agencies_without_a_search_key_still_uses_the_crawl(session, source):
    await source.execute(
        SIGNAL,
        dict(board="talentco", company="TalentCo", open_jobs=10, client_posts=6, titles=["SOC Analyst"]),
    )
    assert await find(session, source, "security", client=None) == (1, 0)
    saved = (await session.scalars(select(Agency))).one()
    assert (saved.key, saved.source, saved.website) == ("board:talentco", "crawl", None)


def test_the_sheet_keeps_agencies_whose_site_is_about_the_niche():
    crawl = SimpleNamespace(
        name="TalentCo", website=None, evidence="6 of 10 postings mention a client", source="crawl"
    )
    cyber = SimpleNamespace(
        name="Shield Talent", website="shieldtalent.com", evidence="search", source="search"
    )
    generic = SimpleNamespace(name="Any Staff", website="anystaff.com", evidence="search", source="search")
    sites = {
        "agency:shieldtalent.com": {"topics": {"security": 9}, "emails": ["dana@shieldtalent.com"],
                                    "people": [{"name": "Dana Whitfield", "role": "Founder", "profile_url": "https://www.linkedin.com/in/dana/"}]},
        "agency:anystaff.com": {"topics": {"security": 1}, "emails": [], "people": []},
    }  # fmt: skip
    rows = to_csv([crawl, cyber, generic], sites, "security").splitlines()
    assert rows[0].split(",")[0] == COLUMNS[0] and len(rows) == 3
    assert "Dana Whitfield (Founder)" in rows[2] and "dana@shieldtalent.com" in rows[2]
