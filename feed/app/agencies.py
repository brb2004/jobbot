import argparse
import asyncio
import sys

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_core import get_settings
from app.core.db_core import SessionLocal, SourceLocal, engine, source_engine
from app.db.models_db import Agency
from app.feed import contacts_feed
from app.feed.niches_feed import NICHES
from app.prospects.crawl_prospects import agencies_from_crawl
from app.prospects.search_prospects import agencies_from_search
from app.prospects.sheet_prospects import contact_key, to_csv


async def save(s: AsyncSession, key: str, agency: dict, source: str) -> None:
    row = {"name": agency["name"], "website": agency["website"], "evidence": agency["evidence"],
           "niche_roles": agency.get("niche_roles", 0), "source": source}  # fmt: skip
    stmt = insert(Agency).values(key=key, **row)
    await s.execute(stmt.on_conflict_do_update(index_elements=[Agency.key], set_=row))


async def find(
    s: AsyncSession, source: AsyncSession, niche: str, client: httpx.AsyncClient | None = None
) -> tuple[int, int]:
    crawled = await agencies_from_crawl(source, niche)
    key = get_settings().BRAVE_API_KEY
    searched = await agencies_from_search(client, key, niche) if key and client else {}
    for k, a in crawled.items():
        await save(s, k, a, "crawl")
    for host, a in searched.items():
        await save(s, f"site:{host}", a, "search")
        await contacts_feed.track(contact_key(host), a["name"], host)
    await s.commit()
    return len(crawled), len(searched)


async def sheet(s: AsyncSession, niche: str) -> str:
    agencies = (
        await s.scalars(select(Agency).order_by(Agency.source, Agency.niche_roles.desc(), Agency.name))
    ).all()
    sites = await contacts_feed.companies([contact_key(a.website) for a in agencies if a.website])
    return to_csv(agencies, sites, niche)


async def main(args: argparse.Namespace) -> None:
    async with SessionLocal() as s, SourceLocal() as source, httpx.AsyncClient(timeout=15) as client:
        if args.command == "find":
            crawled, searched = await find(s, source, args.niche, client)
            print(f"agencies from the crawl: {crawled}  from search: {searched}", file=sys.stderr)
        else:
            sys.stdout.write(await sheet(s, args.niche))
    await engine.dispose()
    await source_engine.dispose()


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="python -m app.agencies")
    p.add_argument("command", choices=("find", "csv"))
    p.add_argument("niche", nargs="?", default="security", choices=tuple(NICHES))
    asyncio.run(main(p.parse_args()))
