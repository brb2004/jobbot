from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, not_, or_, select

from app.db.models_db import Funding, Job, Startup
from app.ingest.hn_ingest import PREFIX as HN

FRESH_DAYS = 180
CRAWL_DAYS = 365


def is_startup(board: str | None, yc: frozenset) -> bool:
    return bool(board) and (board.startswith(HN) or board in yc)


def since(days: int):
    return (datetime.now(UTC) - timedelta(days=days)).date()


def funded_boards(days: int = FRESH_DAYS):
    return select(Funding.board).where(Funding.board.is_not(None), Funding.filed_on >= since(days)).distinct()


def startup_clause():
    return and_(Job.board.is_not(None), or_(Job.board.like(f"{HN}%"), Job.board.in_(select(Startup.board))))


def funded_clause():
    return and_(Job.board.is_not(None), Job.board.in_(funded_boards()), not_(startup_clause()))


def special_clause():
    return or_(startup_clause(), funded_clause())
