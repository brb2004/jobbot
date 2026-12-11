import asyncio
import logging
from datetime import UTC, datetime

import httpx
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config_core import get_settings
from app.core.db_core import SessionLocal, engine
from app.db.models_db import Issue
from app.ingest.github_ingest import LABELS, LANGUAGES, row, search, search_query
from app.services.skills_services import default_tagger

log = logging.getLogger(__name__)


async def save(s: AsyncSession, rows: list[dict]) -> None:
    if not rows:
        return
    stmt = insert(Issue).values(rows)
    keep = {c: stmt.excluded[c] for c in rows[0] if c != "id"}
    await s.execute(stmt.on_conflict_do_update(index_elements=[Issue.id], set_=keep))
    await s.commit()


GIVE_UP = 3


async def crawl(client: httpx.AsyncClient, s: AsyncSession, now: datetime) -> tuple[int, int]:
    tagger, saved, failed, in_a_row = default_tagger(), 0, 0, 0
    for label, language in ((label, lang) for label in LABELS for lang in LANGUAGES):
        if in_a_row >= GIVE_UP:
            log.warning("issue search: %d failures in a row, stopping early", in_a_row)
            return saved, failed + 1
        try:
            nodes = await search(client, search_query(label, language, now))
        except httpx.HTTPError as e:
            log.warning("issue search %s / %s failed: %s", label, language, repr(e)[:200])
            failed, in_a_row = failed + 1, in_a_row + 1
            continue
        in_a_row = 0
        rows = {r["id"]: r for n in nodes if (r := row(n, tagger, now))}
        await save(s, list(rows.values()))
        saved += len(rows)
    return saved, failed


async def main() -> None:
    token = get_settings().GITHUB_TOKEN
    if not token:
        print("issues: GITHUB_TOKEN not set, skipping")
        return
    now = datetime.now(UTC)
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "SkillFit (https://skillfit.dev)"}
    async with httpx.AsyncClient(timeout=30, headers=headers) as client, SessionLocal() as s:
        saved, failed = await crawl(client, s, now)
        if saved and not failed:
            await s.execute(delete(Issue).where(Issue.seen_at < now))
            await s.commit()
    await engine.dispose()
    print(f"issues saved: {saved}  searches failed: {failed}")


if __name__ == "__main__":
    asyncio.run(main())
