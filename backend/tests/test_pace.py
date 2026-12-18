import httpx
import pytest

import app.ingest.crawl_ingest as crawl_ingest
from app.ingest import pace_ingest
from app.ingest.pace_ingest import SLOWEST, Pace, pace_for


def test_the_pace_doubles_on_push_back_and_recovers_slowly(monkeypatch):
    monkeypatch.setattr(pace_ingest, "FASTEST", 0.05)
    pace = Pace()
    pace.pushed_back()
    pace.pushed_back()
    assert round(pace.gap, 6) == 0.2
    pace.went_through()
    assert 0.05 < pace.gap < 0.2
    for _ in range(50):
        pace.pushed_back()
    assert pace.gap == SLOWEST


async def test_a_429_slows_every_later_request_to_that_host_but_not_others(monkeypatch):
    monkeypatch.setattr(crawl_ingest, "TRIES", 1)

    def answer(r: httpx.Request) -> httpx.Response:
        return httpx.Response(429 if r.url.host == "busy.example" else 200)

    async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as c:
        await crawl_ingest._get(c, "https://busy.example/jobs")
        await crawl_ingest._get(c, "https://calm.example/jobs")
    assert pace_for("busy.example").gap > 0 and pace_for("calm.example").gap == 0


async def test_after_five_refusals_at_the_slowest_pace_the_crawler_stops_asking(monkeypatch):
    monkeypatch.setattr(crawl_ingest, "TRIES", 1)
    monkeypatch.setattr(pace_ingest, "SLOWEST", 0)
    seen = []

    def answer(r: httpx.Request) -> httpx.Response:
        seen.append(r.url.path)
        return httpx.Response(429)

    async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as c:
        for _ in range(5):
            await crawl_ingest._get(c, "https://busy.example/jobs")
        with pytest.raises(pace_ingest.RateLimited):
            await crawl_ingest._get(c, "https://busy.example/jobs")
    assert len(seen) == 5 and pace_for("busy.example").tired


def test_one_success_clears_the_strikes():
    pace = Pace(gap=SLOWEST)
    for _ in range(4):
        pace.pushed_back()
    pace.went_through()
    assert pace.strikes == 0 and not pace.tired
