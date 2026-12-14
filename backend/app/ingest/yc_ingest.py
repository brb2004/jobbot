import re
from urllib.parse import urlparse

import httpx

URL = "https://yc-oss.github.io/api/companies/all.json"
MAX_TEAM = 300
MIN_OPENINGS = 3
LIVE = {"Active"}
SEASONS = {"Winter": "W", "Spring": "X", "Summer": "S", "Fall": "F"}
LONG_BATCH = re.compile(r"^(Winter|Spring|Summer|Fall) (\d{4})$")
PREFIXES = ("ashby:", "lever:", "hn:")
WEB_PARTS = {"www", "com", "io", "ai", "co", "dev", "app", "org", "net", "so", "xyz", "inc", "hq", "tech"}


def norm(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def short_batch(batch: str | None) -> str | None:
    found = LONG_BATCH.match(batch or "")
    return f"{SEASONS[found[1]]}{found[2][2:]}" if found else batch or None


def domain_stem(website: str | None) -> str:
    host = urlparse(website if "//" in (website or "") else f"//{website or ''}").hostname or ""
    parts = [p for p in host.split(".") if p not in WEB_PARTS]
    return norm(parts[-1]) if parts else ""


def startup(company: dict) -> bool:
    size = company.get("team_size")
    return company.get("status") in LIVE and (size is None or size <= MAX_TEAM)


def lookup(companies: list[dict]) -> dict[str, dict]:
    found: dict[str, dict] = {}
    for c in filter(startup, companies):
        for key in (norm(c.get("slug")), norm(c.get("name")), domain_stem(c.get("website"))):
            if len(key) > 2:
                found.setdefault(key, c)
    return found


def board_key(slug: str) -> str:
    return norm(next((slug[len(p) :] for p in PREFIXES if slug.startswith(p)), slug))


def plausible(c: dict, openings: int) -> bool:
    size = c.get("team_size")
    return size is None or openings <= max(MIN_OPENINGS, size)


def link(companies: list[dict], boards: list[tuple[str, str | None, int]]) -> list[dict]:
    known = lookup(companies)
    rows = []
    for slug, name, openings in boards:
        c = known.get(board_key(slug)) or known.get(norm(name))
        if c and plausible(c, openings):
            rows.append(row(slug, c))
    return rows


def row(board: str, c: dict) -> dict:
    return {
        "board": board,
        "name": (c.get("name") or "")[:200],
        "batch": (short_batch(c.get("batch")) or "")[:12] or None,
        "team_size": c.get("team_size"),
        "one_liner": (c.get("one_liner") or "")[:300] or None,
        "yc_slug": c.get("slug"),
    }


async def companies(client: httpx.AsyncClient) -> list[dict]:
    r = await client.get(URL)
    r.raise_for_status()
    return r.json()
