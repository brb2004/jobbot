import logging

import httpx
from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_db import Job
from app.ingest.crawl_ingest import save_name, save_postings
from app.ingest.hn_ingest import PREFIX, by_company, comments, threads

log = logging.getLogger(__name__)


async def crawl_hn(client: httpx.AsyncClient, s: AsyncSession) -> tuple[int, int]:
    try:
        found = [c for t in await threads(client) for c in await comments(client, t.get("kids") or [])]
    except httpx.HTTPError as e:
        log.warning("hacker news crawl failed: %s", repr(e)[:200])
        return 0, 0
    if not found:
        return 0, 0
    new, listed = 0, []
    for key, (company, postings) in by_company(found).items():
        await save_name(s, key, company)
        new += await save_postings(s, key, postings)
        listed += [p.external_id for p in postings]
    return new, await close_gone(s, listed)


async def close_gone(s: AsyncSession, listed: list[str]) -> int:
    stmt = (
        update(Job)
        .where(Job.board.like(f"{PREFIX}%"), Job.closed_at.is_(None), Job.external_id.not_in(listed or ["-"]))
        .values(closed_at=func.now())
    )
    closed = (await s.execute(stmt)).rowcount
    await s.commit()
    return closed
