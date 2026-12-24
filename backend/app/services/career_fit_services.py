"""Job-level evidence for the offline matcher. Avoid inferring seniority from pay alone."""

import re

from app.services.requirements_services import years_from_title
from app.services.scoring_services import LANGUAGES

JUNIOR = re.compile(
    r"\b(?:new[- ]grad(?:uate)?|entry[- ]level|junior|jr|associate|(?:engineer|developer) (?:i|1))\b", re.I
)
SERVER = {"APIs", "REST", "gRPC", "GraphQL", "FastAPI", "Django", "Flask", "Microservices"}
DATABASE = {"SQL", "PostgreSQL", "MongoDB", "Redis", "MySQL", "SQLite", "NoSQL"}


def experience_gap(job, years):
    if years is None:
        return None
    stated = job.years
    if stated is None:
        stated = years_from_title(job.title)
    if stated is None and JUNIOR.search(job.title):
        stated = 0
    return None if stated is None else max(0, stated - years)


def backend_stack(groups, mine):
    """Look for a shared language, server technology and database."""
    # A single alternative group can supply at most one piece of evidence.
    language, server, database = (
        {i for i, group in enumerate(groups) if group & mine & area} for area in (LANGUAGES, SERVER, DATABASE)
    )
    return any(database - {i, j} for i in language for j in server if i != j)


def career_limits(job, mine, target, years, role, skills):
    limits = {}
    seniority = years_from_title(job.title)
    if years is not None and seniority is not None and seniority >= 5 and seniority - years >= 3:
        limits["senior title"] = 0.34 if years < 2 else 0.49
    if (
        target == "backend"
        and role == 1
        and 0.2 <= skills < 0.25
        and len(job.required) >= 10
        and backend_stack(job.required, mine)
    ):
        limits["low coverage"] = 0.35 + 0.35 * skills
    named = set().union(*(g for g in job.required if g <= LANGUAGES))
    if target in {"backend", "frontend", "fullstack"} and named and not named & mine:
        limits["no shared language"] = 0.49
    if years == 0 and not job.soft and job.years is not None and job.years >= 2:
        limits["professional experience"] = 0.49 if job.years == 2 else 0.45
    return limits
