from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text, update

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


async def test_job_boards_that_post_for_clients_show_up_as_agency_signals(session):
    rows = [
        ROW | {"board": "talentco", "external_id": str(i), "title": f"Security Engineer {i}",
               "description": "Our client, a funded startup, needs a security engineer." if i < 3 else "We build things."}
        for i in range(4)
    ]  # fmt: skip
    await upsert(session, inline_upsert, rows)
    found = (
        await session.execute(
            text("SELECT open_jobs, client_posts FROM feed_agency_signals WHERE board = 'talentco'")
        )
    ).one()
    assert tuple(found) == (4, 3)
