import argparse
import asyncio
import sys

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_core import get_settings
from app.core.db_core import SourceLocal, source_engine
from app.feed.build_feed import build
from app.feed.contacts_feed import officers
from app.feed.csv_feed import to_csv
from app.feed.niches_feed import NICHES


async def sheet(source: AsyncSession, niche: str) -> str:
    settings = get_settings()
    companies = await build(source, niche, settings.FRESH_DAYS, settings.NEW_DAYS)
    people = await officers([c["board"] for c in companies])
    for c in companies:
        c["officers"] = people.get(c["board"], [])
    return to_csv(companies, niche)


async def main(niche: str) -> None:
    async with SourceLocal() as source:
        sys.stdout.write(await sheet(source, niche))
    await source_engine.dispose()


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="python -m app.leads")
    p.add_argument("niche", nargs="?", default="security", choices=tuple(NICHES))
    asyncio.run(main(p.parse_args().niche))
