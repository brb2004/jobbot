from datetime import UTC, date, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.feed.niches_feed import in_niche

ROWS = text("""
SELECT j.board, j.company, j.title, j.url, j.location, j.salary_min, j.salary_max, j.salary_currency,
       j.first_seen_at, r.legal_name, r.raised, r.filed_on, r.cik, r.accession
FROM feed_open_jobs j JOIN feed_raises r ON r.board = j.board
WHERE r.filed_on >= :since
""")
SEC = "https://www.sec.gov/Archives/edgar/data"


def filing_url(cik: str, accession: str) -> str:
    return f"{SEC}/{int(cik)}/{accession.replace('-', '')}/"


def pay(roles: list) -> tuple[float | None, float | None]:
    usd = [r for r in roles if (r.salary_currency or "USD").upper() == "USD"]
    low = [r.salary_min for r in usd if r.salary_min]
    high = [r.salary_max for r in usd if r.salary_max]
    return (min(low) if low else None, max(high) if high else None)


def company(roles: list, today: date, new_days: int) -> dict:
    roles = sorted(roles, key=lambda r: r.first_seen_at, reverse=True)
    first = roles[0]
    cutoff = datetime.now(UTC) - timedelta(days=new_days)
    return {
        "board": first.board,
        "company": first.company,
        "legal_name": first.legal_name,
        "raised": first.raised,
        "filed_on": first.filed_on,
        "days_since_raise": (today - first.filed_on).days,
        "filing_url": filing_url(first.cik, first.accession),
        "open_roles": len(roles),
        "new_roles": sum(r.first_seen_at >= cutoff for r in roles),
        "roles": [(r.title, r.url) for r in roles],
        "locations": list(dict.fromkeys(r.location for r in roles if r.location))[:3],
        "pay": pay(roles),
        "officers": [],
    }


async def build(source: AsyncSession, niche: str, fresh_days: int, new_days: int) -> list[dict]:
    today = datetime.now(UTC).date()
    found = (await source.execute(ROWS, {"since": today - timedelta(days=fresh_days)})).all()
    by_board: dict[str, list] = {}
    for r in found:
        if in_niche(niche, r.title):
            by_board.setdefault(r.board, []).append(r)
    rows = [company(roles, today, new_days) for roles in by_board.values()]
    return sorted(rows, key=lambda c: (-c["new_roles"], c["days_since_raise"], c["company"]))
