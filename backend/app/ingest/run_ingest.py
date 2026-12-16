import asyncio
import sys

import httpx

from app.core.db_core import SessionLocal, engine
from app.ingest.boards_ingest import BOARDS_FILE, HEADERS, by_source, load_slugs
from app.ingest.crawl_ingest import crawl_source, retire_dropped
from app.ingest.greenhouse_ingest import fill_descriptions
from app.ingest.run_hn import crawl_hn
from app.services.retention_services import prune
from app.services.startups_services import CRAWL_DAYS, funded_boards

__all__ = ["BOARDS_FILE", "HEADERS", "by_source", "load_slugs", "main"]


async def with_funded(s, keys: list[str]) -> list[str]:
    return keys + [k for k in (await s.scalars(funded_boards(CRAWL_DAYS))).all() if k not in keys]


async def main(keys: list[str], full: bool) -> None:
    async with httpx.AsyncClient(timeout=15, headers=HEADERS) as client, SessionLocal() as s:
        if full:
            keys = await with_funded(s, keys)
        groups = by_source(keys)
        for source, slugs in groups.items():
            if slugs:
                print(source.name, await crawl_source(client, s, source, slugs))
        if full:
            print(f"jobs closed from boards no longer listed: {await retire_dropped(s, keys)}")
            print("hacker news (new, closed):", await crawl_hn(client, s))
        filled = await fill_descriptions(client, s)
        pruned = await prune(s)
    await engine.dispose()
    print(f"descriptions filled: {filled}", pruned)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or load_slugs(BOARDS_FILE.read_text()), full=not sys.argv[1:]))
