import asyncio
import logging
import re

import httpx

from app.ingest.ashby_ingest import ASHBY
from app.ingest.crawl_ingest import Source
from app.ingest.greenhouse_ingest import GREENHOUSE
from app.ingest.lever_ingest import LEVER
from app.ingest.yc_ingest import norm

log = logging.getLogger(__name__)
SOURCES = (GREENHOUSE, ASHBY, LEVER)
PAUSE = 0.5
LEGAL = {
    "inc",
    "llc",
    "corp",
    "corporation",
    "co",
    "ltd",
    "limited",
    "lp",
    "pbc",
    "holdings",
    "company",
    "the",
}
FILLER = {"labs", "lab", "technologies", "technology", "ai", "software", "systems", "hq", "io", "app"}


def words(company: str) -> list[str]:
    found = re.findall(r"[a-z0-9]+", company.lower())
    while found and found[-1] in LEGAL:
        found.pop()
    return [w for w in found if w != "the"]


def candidates(company: str) -> list[str]:
    parts = words(company)
    core = [w for w in parts if w not in FILLER] or parts
    options = ["".join(parts), "-".join(parts), "".join(core), "-".join(core)]
    return [o for i, o in enumerate(options) if len(o) > 2 and o not in options[:i]]


def same_company(company: str, board_name: str | None) -> bool:
    if board_name is None:
        return True
    a, b = norm(" ".join(words(company))), norm(board_name)
    return bool(a and b) and (a.startswith(b) or b.startswith(a))


async def _try(client: httpx.AsyncClient, source: Source, slug: str) -> bool:
    await asyncio.sleep(PAUSE)
    try:
        got = await source.fetch_board(client, slug)
    except Exception as e:
        log.warning("probe %s %s failed: %s", source.name, slug, repr(e)[:120])
        return False
    return bool(got and got[1])


async def find_board(client: httpx.AsyncClient, company: str) -> str | None:
    for slug in candidates(company):
        for source in SOURCES:
            if await _try(client, source, slug):
                name = await source.fetch_name(client, slug) if source is GREENHOUSE else None
                if same_company(company, name):
                    return source.key(slug)
    return None
