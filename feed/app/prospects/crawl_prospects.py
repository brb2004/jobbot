from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.feed.niches_feed import in_niche

SIGNALS = text(
    "SELECT board, company, open_jobs, client_posts, titles FROM feed_agency_signals WHERE client_posts >= :least"
)
MIN_POSTS = 2
MIN_SHARE = 0.3


def agency(row, niche: str) -> dict | None:
    if row.client_posts < MIN_POSTS or row.client_posts / row.open_jobs < MIN_SHARE:
        return None
    niche_roles = sum(in_niche(niche, t) for t in row.titles or [])
    if not niche_roles:
        return None
    evidence = f"{row.client_posts} of {row.open_jobs} postings mention a client; e.g. {row.titles[0]}"
    return {"name": row.company, "website": None, "evidence": evidence[:300], "niche_roles": niche_roles}


async def agencies_from_crawl(source: AsyncSession, niche: str) -> dict[str, dict]:
    rows = (await source.execute(SIGNALS, {"least": MIN_POSTS})).all()
    return {f"board:{r.board}": a for r in rows if (a := agency(r, niche))}
