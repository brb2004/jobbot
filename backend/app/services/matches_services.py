from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_db import Application, Board, Funding, Job, MatchScore, Resume, Startup
from app.services.startups_services import funded_clause, special_clause, startup_clause

SHOW = 20


def marked(user_id: UUID):
    return select(Application.job_id).where(Application.user_id == user_id)


async def _resume(s: AsyncSession, user_id: UUID, resume_id: UUID | None) -> UUID | None:
    if resume_id is not None:
        return resume_id
    return await s.scalar(
        select(Resume.id).where(Resume.user_id == user_id).order_by(Resume.created_at, Resume.id).limit(1)
    )


def _matches(user_id: UUID, resume_id: UUID | None):
    return (
        select(
            Job.id.label("job_id"),
            Job.title,
            MatchScore.score,
            Job.url,
            func.coalesce(Board.name, Job.board).label("company"),
            Job.location,
            MatchScore.detail,
        )
        .join(MatchScore, MatchScore.job_id == Job.id)
        .outerjoin(Board, Board.slug == Job.board)
        .join(Resume, Resume.id == MatchScore.resume_id)
        .where(Resume.user_id == user_id, Resume.id == resume_id)
        .where(Job.closed_at.is_(None))
        .where(Job.id.not_in(marked(user_id)))
        .order_by(MatchScore.score.desc(), Job.id)
        .limit(SHOW)
    )


async def for_user(s: AsyncSession, user_id: UUID, resume_id: UUID | None = None):
    stmt = _matches(user_id, await _resume(s, user_id, resume_id)).where(~special_clause())
    return (await s.execute(stmt)).all()


async def startups_for_user(s: AsyncSession, user_id: UUID, resume_id: UUID | None = None):
    stmt = (
        _matches(user_id, await _resume(s, user_id, resume_id))
        .add_columns(
            Startup.batch,
            Startup.team_size,
            Startup.one_liner,
            Startup.yc_slug,
            Job.board.label("board"),
            Job.description,
        )
        .outerjoin(Startup, Startup.board == Job.board)
        .where(startup_clause())
    )
    return (await s.execute(stmt)).all()


def _latest_raise():
    return (
        select(Funding.board, Funding.company.label("legal_name"), Funding.raised, Funding.filed_on, Funding.cik, Funding.accession)
        .where(Funding.board.is_not(None))
        .ext(distinct_on(Funding.board))
        .order_by(Funding.board, Funding.filed_on.desc())
        .subquery()
    )  # fmt: skip


async def funded_for_user(s: AsyncSession, user_id: UUID, resume_id: UUID | None = None):
    f = _latest_raise()
    stmt = (
        _matches(user_id, await _resume(s, user_id, resume_id))
        .add_columns(
            f.c.legal_name, f.c.raised, f.c.filed_on, f.c.cik, f.c.accession, Job.board.label("board")
        )
        .join(f, f.c.board == Job.board)
        .where(funded_clause())
    )
    return (await s.execute(stmt)).all()
