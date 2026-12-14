from sqlalchemy import and_, or_, select

from app.db.models_db import Job, Startup
from app.ingest.hn_ingest import PREFIX as HN


def is_startup(board: str | None, yc: frozenset) -> bool:
    return bool(board) and (board.startswith(HN) or board in yc)


def startup_clause():
    return and_(Job.board.is_not(None), or_(Job.board.like(f"{HN}%"), Job.board.in_(select(Startup.board))))
