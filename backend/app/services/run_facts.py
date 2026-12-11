import asyncio
import logging
import time

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_core import get_settings
from app.core.db_core import SessionLocal, engine
from app.db.models_db import Job, JobFact, MatchScore
from app.services.facts_services import extract, invented

LIMIT, BUDGET_S, GIVE_UP = 200, 6000, 3
log = logging.getLogger(__name__)


async def pending(s: AsyncSession, limit: int) -> list[Job]:
    best = (
        select(MatchScore.job_id, func.max(MatchScore.score).label("best"))
        .group_by(MatchScore.job_id)
        .subquery()
    )
    stmt = (
        select(Job)
        .join(best, best.c.job_id == Job.id)
        .outerjoin(JobFact, JobFact.job_id == Job.id)
        .where(JobFact.job_id.is_(None), Job.closed_at.is_(None), Job.description.is_not(None))
        .order_by(best.c.best.desc(), Job.id)
        .limit(limit)
    )
    return list((await s.scalars(stmt)).all())


def posting(job: Job) -> str:
    return f"{job.title}\nLocation: {job.location or 'not stated'}\n\n{job.description}"


async def read(client: httpx.AsyncClient, s: AsyncSession, job: Job, url: str, model: str) -> None:
    text = posting(job)
    facts = await extract(client, url, model, text)
    s.add(JobFact(job_id=job.id, **facts.model_dump(), invented=len(invented(facts, text)), model=model))
    await s.commit()


async def read_all(client: httpx.AsyncClient, s: AsyncSession, url: str, model: str) -> tuple[int, int]:
    done, failed, in_a_row, stop_at = 0, 0, 0, time.monotonic() + BUDGET_S
    for job in await pending(s, LIMIT):
        if in_a_row >= GIVE_UP or time.monotonic() > stop_at:
            break
        try:
            await read(client, s, job, url, model)
            done, in_a_row = done + 1, 0
        except (httpx.HTTPError, ValueError) as e:
            await s.rollback()
            log.warning("facts for %s failed: %s", job.id, repr(e)[:200])
            failed, in_a_row = failed + 1, in_a_row + 1
    return done, failed


async def main() -> None:
    settings = get_settings()
    if not settings.OLLAMA_URL:
        print("facts: OLLAMA_URL not set, skipping")
        return
    async with httpx.AsyncClient(timeout=180) as client, SessionLocal() as s:
        done, failed = await read_all(client, s, settings.OLLAMA_URL, settings.OLLAMA_MODEL)
    await engine.dispose()
    print(f"facts read: {done}  failed: {failed}")


if __name__ == "__main__":
    asyncio.run(main())
