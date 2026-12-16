from datetime import UTC, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.feed.niches_feed import in_niche

ROWS = text("""
WITH sizes AS (SELECT board, count(*) AS openings FROM feed_open_jobs GROUP BY board)
SELECT j.board, j.company, j.title, j.url, j.location, j.salary_min, j.salary_max, j.salary_currency,
       j.first_seen_at, s.openings, r.legal_name, r.raised, r.filed_on, r.cik, r.accession
FROM feed_open_jobs j
JOIN sizes s ON s.board = j.board
LEFT JOIN feed_raises r ON r.board = j.board AND r.filed_on >= :raised_since
WHERE j.first_seen_at >= :seen_since AND s.openings <= :max_openings
""")
SEC = "https://www.sec.gov/Archives/edgar/data"
MAX_OPENINGS = 150
CAREERS = (("ashby:", "https://jobs.ashbyhq.com/"), ("lever:", "https://jobs.lever.co/"), ("hn:", None))
GREENHOUSE = "https://job-boards.greenhouse.io/"


def filing_url(cik: str | None, accession: str | None) -> str | None:
    return f"{SEC}/{int(cik)}/{accession.replace('-', '')}/" if cik and accession else None


def careers(board: str) -> str | None:
    for prefix, url in CAREERS:
        if board.startswith(prefix):
            return url and url + board.removeprefix(prefix)
    return GREENHOUSE + board


def pay(roles: list) -> tuple[float | None, float | None]:
    usd = [r for r in roles if (r.salary_currency or "USD").upper() == "USD"]
    low = [r.salary_min for r in usd if r.salary_min]
    high = [r.salary_max for r in usd if r.salary_max]
    return (min(low) if low else None, max(high) if high else None)


def company(roles: list, new_days: int) -> dict:
    roles = sorted(roles, key=lambda r: r.first_seen_at, reverse=True)
    first, now = roles[0], datetime.now(UTC)
    return {
        "board": first.board,
        "company": first.company,
        "careers": careers(first.board),
        "openings": first.openings,
        "raised": first.raised,
        "filed_on": first.filed_on,
        "days_since_raise": (now.date() - first.filed_on).days if first.filed_on else None,
        "filing_url": filing_url(first.cik, first.accession),
        "open_roles": len(roles),
        "new_roles": sum(r.first_seen_at >= now - timedelta(days=new_days) for r in roles),
        "roles": [(r.title, r.url) for r in roles],
        "locations": list(dict.fromkeys(r.location for r in roles if r.location))[:3],
        "pay": pay(roles),
        "officers": [],
    }


def ranked(c: dict) -> tuple:
    return (-c["new_roles"], c["days_since_raise"] is None, c["days_since_raise"] or 0, c["company"])


async def build(
    source: AsyncSession, niche: str, fresh_days: int, new_days: int, window_days: int = 30
) -> list[dict]:
    now = datetime.now(UTC)
    params = {
        "raised_since": (now - timedelta(days=fresh_days)).date(),
        "seen_since": now - timedelta(days=window_days),
        "max_openings": MAX_OPENINGS,
    }
    by_board: dict[str, list] = {}
    for r in (await source.execute(ROWS, params)).all():
        if in_niche(niche, r.title):
            by_board.setdefault(r.board, []).append(r)
    return sorted((company(roles, new_days) for roles in by_board.values()), key=ranked)
