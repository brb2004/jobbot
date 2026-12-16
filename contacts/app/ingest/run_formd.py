import asyncio
import logging

import httpx
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_core import get_settings
from app.core.db_core import SessionLocal, engine
from app.db.models_db import Company, Person
from app.ingest.formd_ingest import SOURCE, doc_url, filing_url, people

log = logging.getLogger(__name__)
PAUSE = 0.15
LIMIT = 300


def unread():
    return (
        select(Company.key, Company.cik, Company.accession)
        .where(Company.cik.is_not(None), Company.accession.is_not(None))
        .where(Company.read_accession.is_distinct_from(Company.accession))
        .limit(LIMIT)
    )


async def read_one(client: httpx.AsyncClient, s: AsyncSession, key: str, cik: str, accession: str) -> int:
    await asyncio.sleep(PAUSE)
    r = await client.get(doc_url(cik, accession))
    r.raise_for_status()
    found = people(r.content)
    await s.execute(delete(Person).where(Person.company_key == key, Person.source == SOURCE))
    s.add_all(
        Person(company_key=key, source=SOURCE, source_url=filing_url(cik, accession), **p) for p in found
    )
    await s.execute(update(Company).where(Company.key == key).values(read_accession=accession))
    await s.commit()
    return len(found)


async def read_all(client: httpx.AsyncClient, s: AsyncSession) -> tuple[int, int]:
    saved = failed = 0
    for key, cik, accession in (await s.execute(unread())).all():
        try:
            saved += await read_one(client, s, key, cik, accession)
        except Exception as e:
            await s.rollback()
            failed += 1
            log.warning("form d people for %s failed: %s", key, repr(e)[:150])
    return saved, failed


async def main() -> None:
    agent = f"SkillFit contacts {get_settings().SEC_CONTACT}"
    async with (
        httpx.AsyncClient(timeout=30, headers={"User-Agent": agent}) as client,
        SessionLocal() as s,
    ):
        saved, failed = await read_all(client, s)
    await engine.dispose()
    print(f"people saved: {saved}  filings failed: {failed}")


if __name__ == "__main__":
    asyncio.run(main())
