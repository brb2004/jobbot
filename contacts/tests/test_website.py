from pathlib import Path

import httpx
from sqlalchemy import select

from app.db.models_db import Company, Person
from app.ingest.run_website import allowed, read_all
from app.ingest.website_ingest import pages, read

TEAM = (Path(__file__).parent / "fixtures" / "team.html").read_bytes()


def test_only_the_homepage_about_team_and_contact_pages_are_read():
    assert pages("shieldtalent.com/careers")[:3] == [
        "https://shieldtalent.com/",
        "https://shieldtalent.com/about",
        "https://shieldtalent.com/about-us",
    ]
    assert len(pages("https://shieldtalent.com")) == 7


def test_a_team_page_gives_names_titles_profiles_emails_and_focus():
    page = read(TEAM, "https://shieldtalent.com/team")
    assert page["people"] == [
        {"name": "Dana Whitfield", "role": "Founder & Managing Director"},
        {"name": "Marcus Lee", "role": "Principal Recruiter"},
        {"name": "Priya Shah", "role": "Head of Delivery"},
    ]
    assert page["profiles"] == {"Dana Whitfield": "https://www.linkedin.com/in/danawhitfield/"}
    assert page["emails"] == ["dana@shieldtalent.com", "hello@shieldtalent.com"]
    assert page["topics"]["security"] >= 4


def test_a_broken_page_gives_nothing_instead_of_an_error():
    assert read(b"", "https://x.com/")["people"] == []


def _site(blocked: str = ""):
    def answer(r: httpx.Request) -> httpx.Response:
        if r.url.path == "/robots.txt":
            return httpx.Response(200, text=f"User-agent: *\nDisallow: {blocked}\n" if blocked else "")
        if r.url.path == "/team":
            return httpx.Response(200, content=TEAM, headers={"content-type": "text/html; charset=utf-8"})
        return httpx.Response(404)

    return httpx.AsyncClient(transport=httpx.MockTransport(answer), follow_redirects=True)


async def test_pages_the_site_blocks_in_robots_txt_are_skipped():
    assert "https://shieldtalent.com/team" not in await allowed(_site("/team"), "shieldtalent.com")
    assert "https://shieldtalent.com/team" in await allowed(_site(), "shieldtalent.com")


async def test_people_found_on_the_website_are_saved_with_the_page_they_came_from(session, monkeypatch):
    monkeypatch.setattr("app.ingest.run_website.PAUSE", 0)
    session.add(Company(key="agency:shieldtalent.com", name="Shield Talent", website="shieldtalent.com"))
    await session.commit()
    assert await read_all(_site(), session) == (1, 3, 0)
    assert await read_all(_site(), session) == (0, 0, 0)
    dana = await session.scalar(select(Person).where(Person.name == "Dana Whitfield"))
    assert (dana.source, dana.source_url, dana.profile_url) == (
        "website",
        "https://shieldtalent.com/team",
        "https://www.linkedin.com/in/danawhitfield/",
    )
    company = await session.get(Company, "agency:shieldtalent.com", populate_existing=True)
    assert (
        company.emails == ["dana@shieldtalent.com", "hello@shieldtalent.com"]
        and company.topics["security"] >= 4
    )
