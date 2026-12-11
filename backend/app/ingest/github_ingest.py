import asyncio
import logging
from datetime import datetime, timedelta

import httpx

from app.services.skills_services import Tagger

API = "https://api.github.com/graphql"
LABELS = ("good first issue", "help wanted")
LANGUAGES = (
    "Python", "TypeScript", "JavaScript", "Go", "Rust", "Java", "C#", "C++", "C", "Ruby", "PHP", "Kotlin",
    "Swift", "Shell",
)  # fmt: skip
PAGE, MAX_PAGES = 100, 5
PAUSE, DEFAULT_WAIT, MAX_WAIT = 2.0, 60, 300
MIN_STARS, PUSHED_DAYS, UPDATED_DAYS = 25, 60, 90
log = logging.getLogger(__name__)

QUERY = """
query($q: String!, $after: String) {
  search(query: $q, type: ISSUE, first: 100, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on Issue {
      databaseId number title url updatedAt
      comments { totalCount }
      labels(first: 10) { nodes { name } }
      repository { nameWithOwner stargazerCount pushedAt isArchived
        primaryLanguage { name } repositoryTopics(first: 10) { nodes { topic { name } } } }
    } }
  }
}
"""


def search_query(label: str, language: str, now: datetime) -> str:
    since = (now - timedelta(days=UPDATED_DAYS)).date().isoformat()
    return (
        f'is:issue is:open is:public archived:false no:assignee label:"{label}" '
        f'language:"{language}" updated:>={since}'
    )


def when(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def healthy(repo: dict, now: datetime) -> bool:
    pushed = repo.get("pushedAt")
    return (
        not repo.get("isArchived")
        and (repo.get("stargazerCount") or 0) >= MIN_STARS
        and bool(pushed)
        and now - when(pushed) <= timedelta(days=PUSHED_DAYS)
    )


def row(node: dict, tagger: Tagger, now: datetime) -> dict | None:
    repo = node.get("repository") or {}
    if not node.get("databaseId") or not healthy(repo, now):
        return None
    language = (repo.get("primaryLanguage") or {}).get("name")
    topics = [t["topic"]["name"].replace("-", " ") for t in repo["repositoryTopics"]["nodes"]]
    labels = [label["name"] for label in node["labels"]["nodes"]]
    core = tagger.tag(language or "")
    return {
        "id": node["databaseId"], "repo": repo["nameWithOwner"], "number": node["number"],
        "title": node["title"][:500], "url": node["url"], "labels": labels, "language": language,
        "skills": sorted(tagger.tag(" ".join([language or "", *topics, node["title"]])) | core),
        "core": sorted(core), "stars": repo["stargazerCount"], "comments": node["comments"]["totalCount"],
        "updated_at": when(node["updatedAt"]), "seen_at": now,
    }  # fmt: skip


async def search(client: httpx.AsyncClient, q: str) -> list[dict]:
    nodes, after = [], None
    for _ in range(MAX_PAGES):
        found = await _page(client, q, after)
        nodes += found.get("nodes") or []
        if not (found.get("pageInfo") or {}).get("hasNextPage"):
            break
        after = found["pageInfo"]["endCursor"]
    return nodes


async def _page(client: httpx.AsyncClient, q: str, after: str | None) -> dict:
    body = {"query": QUERY, "variables": {"q": q, "after": after}}
    await asyncio.sleep(PAUSE)
    r = await client.post(API, json=body)
    if r.status_code in (403, 429):
        await asyncio.sleep(wait_for(r))
        r = await client.post(API, json=body)
    r.raise_for_status()
    return r.json().get("data", {}).get("search") or {}


def wait_for(r: httpx.Response) -> float:
    retry = r.headers.get("retry-after")
    return min(float(retry), MAX_WAIT) if retry and retry.isdigit() else DEFAULT_WAIT
