"""Experimental ranking after eligibility checks. Scores are not probabilities."""

from dataclasses import dataclass

from app.services.career_fit_services import backend_stack, career_limits, experience_gap
from app.services.occupations_services import family, relevance

type Groups = tuple[frozenset[str], ...]


@dataclass(frozen=True)
class JobSignals:
    title: str
    required: Groups
    core: Groups = ()
    preferred: Groups = ()
    mandatory: Groups = ()
    years: int | None = None
    soft: bool = False


@dataclass(frozen=True)
class Result:
    score: float
    occupation: str
    coverage: float
    reasons: tuple[str, ...]


def coverage(groups, mine):
    return sum(bool(g & mine) for g in groups) / len(groups) if groups else None


def rank(job: JobSignals, mine: set[str], target: str, years: int | None) -> Result | None:
    """Each group represents alternatives. Only confirmed mandatory groups veto."""
    if any(not (group & mine) for group in job.mandatory):
        return None
    gap = experience_gap(job, years)
    if gap is not None and gap >= 4 and not job.soft:
        return None
    skills = coverage(job.required or job.mandatory or job.core, mine)
    if not skills:
        return None
    actual = family(job.title)
    role = relevance(target, actual)
    if target == "backend" and actual in {"infra", "systems"} and backend_stack(job.required, mine):
        role = 0.5
    core = coverage(job.core, mine)
    exp = None if gap is None else max(0, 1 - gap * (0.15 if job.soft else 0.3))
    parts = [(35, skills), (30, role), (20, exp), (10, core), (5, coverage(job.preferred, mine))]
    score = sum(w * v for w, v in parts if v is not None) / sum(w for w, v in parts if v is not None)
    limits = _limits(role, skills, core, gap, job.soft, len(job.required))
    limits.update(career_limits(job, mine, target, years, role, skills))
    return Result(round(min([score, *limits.values()]), 4), actual, skills, tuple(limits))


def _limits(role, skills, core, gap, soft, count):
    limits = {}
    if role == 0:
        limits["different occupation"] = 0.34
    if skills < 0.4:
        limits["low coverage"] = (
            0.35 + 0.35 * skills if role == 1 and skills >= 0.25 and skills * count >= 2 else 0.34
        )
    elif skills < 0.6:
        limits["partial coverage"] = 0.64
    if core is not None and core < 1:
        limits["missing core"] = 0.49 if core == 0 else 0.64
    if gap and gap >= 2:
        limits["experience gap"] = 0.64 if soft or gap == 2 else 0.49
    if role == 0.5:
        limits["uncertain role"] = 0.64
    if count < 2:
        limits["sparse evidence"] = 0.64
    return limits


def tier_v2(score: float) -> str:
    bands = [(0.8, "Excellent"), (0.65, "Strong"), (0.5, "Worth applying"), (0.35, "Stretch")]
    return next((name for floor, name in bands if score >= floor), "Hidden")
