import asyncio
import logging
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_core import SessionLocal, engine
from app.db.models_db import Company, Person
from app.ingest.website_ingest import pages, read

log = logging.getLogger(__name__)
AGENT = "SkillFitBot/1.0 (+https://skillfit.dev)"
SOURCE = "website"
PAUSE = 1.0
MAX_BYTES = 1_500_000
REFRESH_DAYS = 30
LIMIT = 100


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").removeprefix("www.")


async def allowed(client: httpx.AsyncClient, website: str) -> list[str]:
    wanted = pages(website)
    rules = RobotFileParser()
    try:
        r = await client.get(wanted[0] + "robots.txt")
        rules.parse(r.text.splitlines() if r.status_code == 200 else [])
    except httpx.HTTPError:
        rules.parse([])
    return [p for p in wanted if rules.can_fetch(AGENT, p)]


async def fetch(client: httpx.AsyncClient, url: str) -> bytes | None:
    await asyncio.sleep(PAUSE)
    try:
        r = await client.get(url)
    except httpx.HTTPError:
        return None
    html_page = r.headers.get("content-type", "").startswith("text/html")
    same_site = _host(str(r.url)) == _host(url)
    return (
        r.content
        if r.status_code == 200 and html_page and same_site and len(r.content) <= MAX_BYTES
        else None
    )


async def read_site(client: httpx.AsyncClient, website: str) -> dict:
    site = {"people": {}, "profiles": {}, "emails": [], "topics": {}}
    for url in await allowed(client, website):
        body = await fetch(client, url)
        if body is None:
            continue
        page = read(body, url)
        for p in page["people"]:
            site["people"].setdefault(p["name"], p | {"source_url": url})
        for name, link in page["profiles"].items():
            site["profiles"].setdefault(name, (link, url))
        site["emails"] = list(dict.fromkeys(site["emails"] + page["emails"]))[:10]
        site["topics"] = {t: site["topics"].get(t, 0) + n for t, n in page["topics"].items()}
    return site


def found_people(site: dict) -> list[dict]:
    people = {n: p | {"profile_url": site["profiles"].get(n, (None,))[0]} for n, p in site["people"].items()}
    for name, (link, url) in site["profiles"].items():
        people.setdefault(name, {"name": name, "role": None, "source_url": url, "profile_url": link})
    return list(people.values())[:20]


async def read_one(client: httpx.AsyncClient, s: AsyncSession, key: str, website: str) -> int:
    site = await read_site(client, website)
    people = found_people(site)
    await s.execute(delete(Person).where(Person.company_key == key, Person.source == SOURCE))
    s.add_all(Person(company_key=key, source=SOURCE, **p) for p in people)
    done = {"emails": site["emails"], "topics": site["topics"], "website_read_at": datetime.now(UTC)}
    await s.execute(update(Company).where(Company.key == key).values(**done))
    await s.commit()
    return len(people)


def due():
    stale = datetime.now(UTC) - timedelta(days=REFRESH_DAYS)
    when = or_(Company.website_read_at.is_(None), Company.website_read_at < stale)
    return select(Company.key, Company.website).where(Company.website.is_not(None), when).limit(LIMIT)


async def read_all(client: httpx.AsyncClient, s: AsyncSession) -> tuple[int, int, int]:
    sites = found = failed = 0
    for key, website in (await s.execute(due())).all():
        try:
            found += await read_one(client, s, key, website)
            sites += 1
        except Exception as e:
            await s.rollback()
            failed += 1
            log.warning("website %s failed: %s", website, repr(e)[:150])
    return sites, found, failed


async def main() -> None:
    headers = {"User-Agent": AGENT}
    async with (
        httpx.AsyncClient(timeout=10, follow_redirects=True, headers=headers) as client,
        SessionLocal() as s,
    ):
        sites, found, failed = await read_all(client, s)
    await engine.dispose()
    print(f"websites read: {sites}  people found: {found}  failed: {failed}")


if __name__ == "__main__":
    asyncio.run(main())
