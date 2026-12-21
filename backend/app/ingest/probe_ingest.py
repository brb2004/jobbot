import asyncio
from dataclasses import dataclass

import httpx

from app.ingest import ashby_ingest, greenhouse_ingest, lever_ingest
from app.ingest.pace_ingest import Pace

URLS = {
    "greenhouse": lambda slug: f"{greenhouse_ingest.API}/{slug}/jobs",
    "ashby": lambda slug: f"{ashby_ingest.API}/{slug}",
    "lever": lambda slug: f"{lever_ingest.API}/{slug}?mode=json",
}
ERRORS = {
    httpx.TimeoutException: "timeout",
    httpx.ConnectError: "connection refused",
    httpx.RemoteProtocolError: "connection dropped",
}
CHALLENGE_MARKS = ("just a moment", "attention required", "access denied", "captcha", "verify you are human")


@dataclass
class Answer:
    board: str
    host: str
    verdict: str
    check: str
    status: int | None


def blocker(headers: httpx.Headers) -> str:
    server = headers.get("server", "").lower()
    if headers.get("cf-mitigated") or "cloudflare" in server:
        return "cloudflare"
    if "akamai" in server or headers.get("akamai-grn"):
        return "akamai"
    return server or "unknown server"


def classify(status: int, headers: httpx.Headers, head: str) -> tuple[str, str]:
    html = "html" in headers.get("content-type", "")
    if status == 200 and not html:
        return "ok", "200 json"
    if status == 200 or (html and any(m in head.lower() for m in CHALLENGE_MARKS)):
        return "refused", f"{blocker(headers)} challenge page"
    if status == 404:
        return "gone", "404"
    if status == 429:
        return "rate limited", "429"
    if status in (401, 403):
        return "refused", f"{blocker(headers)} {status}"
    return "error", str(status)


async def probe(client: httpx.AsyncClient, pace: Pace, source: str, slug: str, key: str) -> Answer:
    url = URLS[source](slug)
    host = httpx.URL(url).host
    await pace.wait()
    try:
        r = await client.get(url)
    except tuple(ERRORS) as e:
        check = next(name for kind, name in ERRORS.items() if isinstance(e, kind))
        return Answer(key, host, "refused", check, None)
    except httpx.HTTPError as e:
        return Answer(key, host, "error", type(e).__name__, None)
    if r.status_code == 429:
        pace.pushed_back()
    verdict, check = classify(r.status_code, r.headers, r.text[:2000])
    return Answer(key, host, verdict, check, r.status_code)


async def probe_all(client: httpx.AsyncClient, boards: list[tuple[str, str, str]]) -> list[Answer]:
    paces = {source: Pace() for source in URLS}

    async def one_source(source: str) -> list[Answer]:
        return [await probe(client, paces[source], s, slug, key) for s, slug, key in boards if s == source]

    groups = await asyncio.gather(*(one_source(source) for source in URLS))
    return [a for group in groups for a in group]
