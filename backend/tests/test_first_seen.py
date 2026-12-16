from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.db.models_db import Job
from app.ingest.upsert_ingest import deferred_upsert, inline_upsert, upsert

ROW = {
    "board": "acme",
    "external_id": "1",
    "title": "Security Engineer",
    "url": "https://x/1",
    "location": "Remote",
}


async def test_a_job_keeps_the_day_it_was_first_seen_when_crawled_again(session):
    await upsert(session, deferred_upsert, [ROW])
    weeks_ago = datetime.now(UTC) - timedelta(days=14)
    await session.execute(update(Job).values(first_seen_at=weeks_ago))
    await upsert(session, deferred_upsert, [ROW | {"title": "Senior Security Engineer"}])
    await upsert(session, inline_upsert, [ROW | {"source_updated_at": "2026-12-01"}])
    job = (await session.scalars(select(Job).execution_options(populate_existing=True))).one()
    assert (job.title, job.first_seen_at) == ("Security Engineer", weeks_ago)
