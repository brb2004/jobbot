from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db.models_db import Job
from app.ingest.crawl_ingest import Posting, save_postings
from app.ingest.greenhouse_ingest import BoardJob
from app.ingest.when_ingest import first_seen, parse_when


def test_posting_dates_parse_from_each_job_board_format():
    assert parse_when("2026-11-02T10:00:00-05:00") == datetime(2026, 11, 2, 15, tzinfo=UTC)
    assert parse_when("2026-11-02T15:00:00Z") == datetime(2026, 11, 2, 15, tzinfo=UTC)
    assert parse_when(1793577600000) == datetime(2026, 11, 2, tzinfo=UTC)
    assert parse_when(None) is None and parse_when("not a date") is None and parse_when(True) is None


def test_a_date_in_the_future_counts_as_now():
    now = datetime(2026, 12, 18, tzinfo=UTC)
    assert first_seen(now + timedelta(days=3), now) == now and first_seen(None, now) == now


def test_greenhouse_jobs_carry_their_first_published_date():
    job = BoardJob(
        id=1, title="SOC Analyst", absolute_url="https://x/1", first_published="2026-10-01T00:00:00Z"
    )
    assert job.posting().posted_at == datetime(2026, 10, 1, tzinfo=UTC)


async def test_a_job_first_seen_today_moves_back_to_its_real_posting_date(session):
    old = datetime(2026, 9, 1, tzinfo=UTC)
    await save_postings(
        session, "datesco", [Posting(external_id="1", title="SOC Analyst", url="https://x/1")]
    )
    await save_postings(
        session, "datesco", [Posting(external_id="1", title="SOC Analyst", url="https://x/1", posted_at=old)]
    )
    await save_postings(
        session, "datesco", [Posting(external_id="1", title="SOC Analyst", url="https://x/1")]
    )
    seen = await session.scalar(select(Job.first_seen_at).where(Job.board == "datesco"))
    assert seen == old
