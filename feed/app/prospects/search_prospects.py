import asyncio
import logging
import re
from urllib.parse import urlparse

import httpx

log = logging.getLogger(__name__)
BRAVE = "https://api.search.brave.com/res/v1/web/search"
PAUSE = 1.1
QUERIES = {
    "security": (
        "cybersecurity recruiting firm",
        "cybersecurity staffing agency",
        "information security recruiters",
    ),
}
CITIES = ("", "New York", "San Francisco", "Austin", "Dallas", "Seattle", "Boston", "Chicago", "Denver",
          "Washington DC", "Atlanta", "Los Angeles", "Raleigh", "remote")  # fmt: skip
DIRECTORIES = re.compile(
    r"(linkedin|indeed|glassdoor|ziprecruiter|clutch|yelp|facebook|instagram|twitter|x\.com|youtube|reddit|wikipedia"
    r"|builtin|dice|monster|upwork|crunchbase|bbb\.org|google|bing|quora|medium|forbes|techtarget|cyberseek|comparably"
    r"|themuse|careerbuilder|simplyhired|lever\.co|greenhouse\.io|ashbyhq|apollo|zoominfo|rocketreach|signalhire)",
    re.IGNORECASE,
)


def domain(url: str) -> str | None:
    host = (urlparse(url).hostname or "").removeprefix("www.")
    return None if not host or DIRECTORIES.search(host) else host


def name_from(title: str, host: str) -> str:
    first = re.split(r"\s+[|–—-]\s+", title or "")[0].strip()
    return first[:200] if 2 < len(first) < 60 else host.split(".")[0].title()


def queries(niche: str) -> list[str]:
    return [f"{q} {city}".strip() for q in QUERIES[niche] for city in CITIES]


async def search(client: httpx.AsyncClient, key: str, query: str) -> list[dict]:
    await asyncio.sleep(PAUSE)
    r = await client.get(
        BRAVE, params={"q": query, "count": 20, "country": "us"}, headers={"X-Subscription-Token": key}
    )
    r.raise_for_status()
    return r.json().get("web", {}).get("results", [])


async def agencies_from_search(client: httpx.AsyncClient, key: str, niche: str) -> dict[str, dict]:
    found: dict[str, dict] = {}
    for query in queries(niche):
        try:
            results = await search(client, key, query)
        except (httpx.HTTPError, ValueError) as e:
            log.warning("search %r failed: %s", query, repr(e)[:120])
            continue
        for hit in results:
            host = domain(hit.get("url", ""))
            if host and host not in found:
                found[host] = {"name": name_from(hit.get("title", ""), host), "website": host,
                               "evidence": f'search: "{query}"'}  # fmt: skip
    return found
