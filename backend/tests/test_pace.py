import httpx

import app.ingest.crawl_ingest as crawl_ingest
import app.ingest.greenhouse_ingest as gh
from app.db.models_db import Job
from app.ingest.pace_ingest import FASTEST, SLOWEST, Pace


def test_the_pace_halves_on_push_back_and_recovers_slowly():
    pace = Pace()
    pace.pushed_back()
    pace.pushed_back()
    assert pace.gap == FASTEST * 4
    pace.went_through()
    assert FASTEST < pace.gap < FASTEST * 4
    for _ in range(50):
        pace.pushed_back()
    assert pace.gap == SLOWEST


async def test_rate_limited_description_fetches_slow_every_worker_down(session, monkeypatch):
    monkeypatch.setattr(crawl_ingest, "TRIES", 1)
    session.add_all([Job(board="busy", external_id=str(i), title=f"Job {i}") for i in range(3)])
    await session.commit()
    pace = Pace(gap=0.001)

    def limited(request):
        return httpx.Response(429)

    async with httpx.AsyncClient(transport=httpx.MockTransport(limited)) as c:
        assert await gh.fill_descriptions(c, session, pace=pace) == 0
    assert round(pace.gap, 6) == 0.008
