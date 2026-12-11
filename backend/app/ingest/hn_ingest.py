import asyncio
import html
import re
from collections import defaultdict

import httpx

from app.core.words_core import has_any
from app.ingest.crawl_ingest import Posting
from app.ingest.text_ingest import html_to_text
from app.services.locations_services import REMOTE
from app.services.places_services import places_named

API = "https://hacker-news.firebaseio.com/v0"
ITEM_URL = "https://news.ycombinator.com/item?id="
PREFIX = "hn:"
THREADS, LOOK_BACK, CONCURRENCY = 2, 8, 8
THREAD_TITLE = re.compile(r"^Ask HN: Who is hiring\?", re.I)
ROLE = re.compile(
    r"engineer|developer|scientist|designer|architect|\bsre\b|devops|analyst|programmer|researcher|"
    r"manager|founding|\blead\b|intern",
    re.I,
)
WORKPLACE = re.compile(r"\b(on-?site|hybrid|in[- ]office)\b", re.I)


async def get(client: httpx.AsyncClient, path: str) -> dict | None:
    r = await client.get(f"{API}/{path}.json")
    r.raise_for_status()
    return r.json()


async def threads(client: httpx.AsyncClient) -> list[dict]:
    user = await get(client, "user/whoishiring") or {}
    found = []
    for item_id in (user.get("submitted") or [])[:LOOK_BACK]:
        item = await get(client, f"item/{item_id}") or {}
        if THREAD_TITLE.match(item.get("title") or ""):
            found.append(item)
        if len(found) == THREADS:
            break
    return found


async def comments(client: httpx.AsyncClient, ids: list[int]) -> list[dict]:
    gate = asyncio.Semaphore(CONCURRENCY)

    async def one(item_id: int) -> dict | None:
        async with gate:
            return await get(client, f"item/{item_id}")

    items = await asyncio.gather(*(one(i) for i in ids), return_exceptions=True)
    return [
        c
        for c in items
        if isinstance(c, dict) and c.get("text") and not c.get("deleted") and not c.get("dead")
    ]


def headline(text: str) -> list[str]:
    first = html.unescape(re.sub(r"<[^>]+>", "", text.split("<p>")[0]))
    return [part.strip() for part in first.split("|") if part.strip()]


def where(parts: list[str]) -> str | None:
    found = [p for p in parts if has_any(p, REMOTE) or WORKPLACE.search(p) or places_named(p)]
    return "; ".join(found)[:300] or None


def parse(comment: dict) -> tuple[str, str, Posting] | None:
    parts = headline(comment["text"])
    roles = [p for p in parts[1:] if ROLE.search(p)]
    if len(parts) < 2 or not roles:
        return None
    company = parts[0][:100]
    slug = re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-")[:90]
    posting = Posting(
        external_id=str(comment["id"]), title=roles[0][:200], url=f"{ITEM_URL}{comment['id']}",
        location=where(parts[1:]), version=str(comment.get("time")), content_html=comment["text"],
        description=html_to_text(comment["text"]),
    )  # fmt: skip
    return (PREFIX + slug, company, posting) if slug else None


def by_company(found: list[dict]) -> dict[str, tuple[str, list[Posting]]]:
    groups: dict[str, tuple[str, list[Posting]]] = defaultdict(lambda: ("", []))
    for key, company, posting in filter(None, map(parse, found)):
        groups[key] = (company, [*groups[key][1], posting])
    return dict(groups)
