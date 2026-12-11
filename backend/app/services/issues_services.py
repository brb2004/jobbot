import unicodedata
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import array
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_db import Issue, Resume
from app.services.preferences_services import get_for
from app.services.skills_services import default_tagger

SHOW, PER_REPO, PRIOR, BEGINNER_BONUS = 30, 2, 1, 0.1
BEGINNER = "good first issue"
MIN_STARS = 100


def fit(issue_skills: set[str], core: set[str], mine: set[str]) -> tuple[float, list[str], list[str]] | None:
    if core and not core & mine:
        return None
    have = sorted(issue_skills & mine)
    if not have:
        return None
    return len(have) / (len(issue_skills) + PRIOR), have, sorted(issue_skills - mine)


def readable(title: str) -> bool:
    return all(c.isascii() or "LATIN" in unicodedata.name(c, "") for c in title if c.isalpha())


def rank(issue: Issue, score: float) -> float:
    beginner = any(label.lower() == BEGINNER for label in issue.labels)
    return score + (BEGINNER_BONUS if beginner else 0)


async def user_skills(s: AsyncSession, user_id: UUID, resume_id: UUID | None) -> set[str]:
    stmt = select(Resume).where(Resume.user_id == user_id).order_by(Resume.created_at, Resume.id)
    if resume_id is not None:
        stmt = stmt.where(Resume.id == resume_id)
    resume = await s.scalar(stmt.limit(1))
    prefs = await get_for(s, user_id)
    tagger = default_tagger()
    typed = set().union(*(tagger.tag(w) for w in (prefs.extra_skills if prefs else [])))
    return tagger.expand(set(resume.skills or []) | typed) if resume else set()


async def for_user(s: AsyncSession, user_id: UUID, resume_id: UUID | None = None) -> list[dict]:
    mine = await user_skills(s, user_id, resume_id)
    if not mine:
        return []
    picks = []
    for issue in (await s.scalars(_candidates(sorted(mine)))).all():
        if readable(issue.title) and (found := fit(set(issue.skills), set(issue.core), mine)):
            score, have, missing = found
            picks.append((rank(issue, score), issue.stars, issue, have, missing))
    picks.sort(key=lambda p: (-p[0], -p[1], p[2].id))
    return [_out(issue, have, missing) for issue, have, missing in _spread(picks)]


def _spread(picks: list) -> list:
    per_repo, out = {}, []
    for _, _, issue, have, missing in picks:
        if per_repo.get(issue.repo, 0) < PER_REPO:
            per_repo[issue.repo] = per_repo.get(issue.repo, 0) + 1
            out.append((issue, have, missing))
        if len(out) == SHOW:
            break
    return out


def _candidates(mine: list[str]):
    wanted = array(mine)
    in_my_language = or_(func.jsonb_array_length(Issue.core) == 0, Issue.core.has_any(wanted))
    return select(Issue).where(in_my_language, Issue.skills.has_any(wanted), Issue.stars >= MIN_STARS)


def _out(issue: Issue, have: list[str], missing: list[str]) -> dict:
    return {
        "id": issue.id, "title": issue.title, "url": issue.url, "repo": issue.repo, "stars": issue.stars,
        "language": issue.language, "labels": issue.labels, "comments": issue.comments,
        "updated_at": issue.updated_at, "have": have, "missing": missing,
    }  # fmt: skip
