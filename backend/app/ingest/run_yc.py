import asyncio
import logging

import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db_core import SessionLocal, engine
from app.db.models_db import Board, Job, Startup
from app.ingest.yc_ingest import companies, link

log = logging.getLogger(__name__)
BATCH = 1000


async def replace(s: AsyncSession, rows: list[dict]) -> int:
    await s.execute(delete(Startup))
    for i in range(0, len(rows), BATCH):
        await s.execute(insert(Startup).values(rows[i : i + BATCH]))
    await s.commit()
    return len(rows)


async def tag(client: httpx.AsyncClient, s: AsyncSession) -> tuple[int, int | None]:
    try:
        found = await companies(client)
    except (httpx.HTTPError, ValueError) as e:
        log.warning("yc directory download failed: %s", repr(e)[:200])
        return 0, None
    openings = func.count(Job.id).filter(Job.closed_at.is_(None))
    stmt = (
        select(Board.slug, Board.name, openings).outerjoin(Job, Job.board == Board.slug).group_by(Board.slug)
    )
    boards = (await s.execute(stmt)).all()
    return len(found), await replace(s, link(found, boards))


async def main() -> None:
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client, SessionLocal() as s:
        found, tagged = await tag(client, s)
    await engine.dispose()
    print(f"yc companies: {found}  boards tagged: {'unchanged' if tagged is None else tagged}")


if __name__ == "__main__":
    asyncio.run(main())
