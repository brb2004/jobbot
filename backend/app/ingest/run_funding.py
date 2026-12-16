import asyncio
import logging
import re
import sys
from datetime import UTC, date, datetime, timedelta

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_core import get_settings
from app.core.db_core import SessionLocal, engine
from app.db.models_db import Board, Funding
from app.ingest.edgar_ingest import doc_url, filings, index_url, keep, parse
from app.ingest.resolve_ingest import find_board
from app.ingest.share_ingest import share

log = logging.getLogger(__name__)
SEC_PAUSE = 0.15
MAX_PROBES = 150
DAILY = 3
BACKFILL = 30


def agent() -> str:
    found = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", get_settings().EMAIL_FROM)
    return f"SkillFit job matcher {found[0] if found else 'github.com/brb2004/jobbot'}"


async def _form(client: httpx.AsyncClient, cik: str, accession: str) -> dict | None:
    await asyncio.sleep(SEC_PAUSE)
    r = await client.get(doc_url(cik, accession))
    r.raise_for_status()
    return parse(r.content)


async def ingest_day(client: httpx.AsyncClient, s: AsyncSession, day: date) -> int:
    r = await client.get(index_url(day))
    if r.status_code in (403, 404):
        return 0
    r.raise_for_status()
    found = filings(r.text)
    have = set((await s.scalars(select(Funding.accession).where(Funding.filed_on == day))).all())
    saved = 0
    for cik, accession in found:
        if accession in have:
            continue
        try:
            form = await _form(client, cik, accession)
        except Exception as e:
            log.warning("form d %s failed: %s", accession, repr(e)[:150])
            continue
        if form and keep(form):
            row = {k: form[k] for k in ("company", "industry", "raised")}
            await s.execute(
                insert(Funding)
                .values(accession=accession, cik=cik, filed_on=day, **row)
                .on_conflict_do_nothing()
            )
            saved += 1
    await s.commit()
    return saved


async def resolve(client: httpx.AsyncClient, s: AsyncSession, limit: int = MAX_PROBES) -> int:
    todo = (
        await s.scalars(
            select(Funding).where(Funding.probed_at.is_(None)).order_by(Funding.filed_on.desc()).limit(limit)
        )
    ).all()
    found = 0
    for f in todo:
        f.board = await find_board(client, f.company)
        f.probed_at = datetime.now(UTC)
        if f.board:
            found += 1
            await s.execute(insert(Board).values(slug=f.board, name=f.company).on_conflict_do_nothing())
        await s.commit()
    return found


async def main(days: int | None) -> None:
    today = datetime.now(UTC).date()
    async with SessionLocal() as s:
        days = days or (DAILY if await s.scalar(select(Funding.accession).limit(1)) else BACKFILL)
        async with httpx.AsyncClient(timeout=30, headers={"User-Agent": agent()}) as sec:
            saved = [await ingest_day(sec, s, today - timedelta(days=n)) for n in range(1, days + 1)]
        async with httpx.AsyncClient(
            timeout=15, headers={"User-Agent": "skillfit-crawler (github.com/brb2004)"}
        ) as ats:
            boards = await resolve(ats, s)
        shared = await share(s)
    await engine.dispose()
    print(f"tech raises saved: {sum(saved)}  job boards found: {boards}  shared with contacts: {shared}")


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if sys.argv[1:] else None))
