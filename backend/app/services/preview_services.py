"""Compare the saved dashboard with an on-demand ranking without recording impressions."""

import asyncio
from collections import Counter

from sqlalchemy import func, select

from app.db.models_db import Board, Job
from app.services import job_index_services, matches_services, preferences_services, resumes_services
from app.services.locations_services import location_blocked, location_ok
from app.services.matching_services import PER_COMPANY
from app.services.matching_v2_services import JobSignals, rank, tier_v2
from app.services.occupations_services import eligible_title
from app.services.preferences_services import degree_ok, for_resume
from app.services.scoring_services import tier
from app.services.skills_services import default_tagger
from app.services.startups_services import startup_clause


def _eligible(row, idx, prefs, target):
    return (
        degree_ok(idx.degree.get(row.id), prefs)
        and eligible_title(
            row.title or "", target, prefs.include_titles, prefs.exclude_titles, prefs.include_presales
        )
        and not location_blocked(row.location)
        and location_ok(row.location, prefs)
    )


def _groups(skills):
    return tuple(frozenset([s]) for s in sorted(skills))


def _ranked(idx, prefs, target, skills, years, skip):
    tagger = default_tagger()
    mine = tagger.expand(set(skills) | set().union(*(tagger.tag(w) for w in prefs.extra_skills)))
    soft = job_index_services.soft_years(idx)
    candidates = set().union(*(idx.index.get(s, ()) for s in mine))
    candidates.update(j for j, core in idx.core.items() if core & mine)
    candidates.difference_update(skip, idx.startups)
    ranked = []
    for row in idx.jobs:
        j = row.id
        if j not in candidates or not _eligible(row, idx, prefs, target):
            continue
        core = idx.core.get(j, frozenset())
        job = JobSignals(
            row.title or "",
            _groups(idx.skills[j] | core),
            core=_groups(core),
            years=idx.years.get(j),
            soft=j in soft,
        )
        result = rank(job, mine, target, years)
        if result and result.score >= 0.35:
            ranked.append((j, result))
    return sorted(ranked, key=lambda pair: (-pair[1].score, -pair[1].coverage, str(pair[0])))


def _pick(idx, ranked):
    seen = set()
    counts = Counter()
    for j, result in ranked:
        role, company = idx.roles.get(j), idx.companies.get(j)
        if (role and role in seen) or (company and counts[company] >= PER_COMPANY):
            continue
        counts[company] += 1
        seen.add(role)
        yield j, result


def _card(row, label, reasons=()):
    return dict(
        job_id=row.job_id,
        title=row.title,
        company=row.company,
        location=row.location,
        tier=label,
        reasons=reasons,
    )


async def compare(s, user_id, resume_id, target):
    resume = await resumes_services._mine(s, user_id, resume_id)
    prefs = for_resume(await preferences_services.get_for(s, user_id), resume.title_prefs)
    years = prefs.years_experience if prefs.years_experience is not None else resume.years_detected
    current = await matches_services.for_user(s, user_id, resume_id)
    skip = set(await s.scalars(matches_services.marked(user_id)))
    idx = await job_index_services.cached_index(s)
    ranked = await asyncio.to_thread(_ranked, idx, prefs, target, resume.skills or [], years, skip)
    preview = await _cards(s, user_id, idx, ranked)
    return {"current": [_card(row, tier(row.score)) for row in current], "preview": preview}


async def _cards(s, user_id, idx, ranked):
    from itertools import islice

    picks = list(islice(_pick(idx, ranked), matches_services.SHOW))
    if not picks:
        return []
    stmt = (
        select(
            Job.id.label("job_id"),
            Job.title,
            Job.location,
            func.coalesce(Board.name, Job.board).label("company"),
        )
        .outerjoin(Board, Board.slug == Job.board)
        .where(
            Job.id.in_([j for j, _ in picks]),
            Job.closed_at.is_(None),
            ~startup_clause(),
            Job.id.not_in(matches_services.marked(user_id)),
        )
    )
    rows = {r.job_id: r for r in await s.execute(stmt)}
    return [_card(rows[j], tier_v2(result.score), result.reasons) for j, result in picks if j in rows]
