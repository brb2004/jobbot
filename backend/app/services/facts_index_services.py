import re

from app.services.places_services import places_named

LEVEL_YEARS = {"entry": 0, "mid": 3, "senior": 5, "staff_plus": 8}
COUNTRIES = {
    "US": "United States", "CA": "Canada", "MX": "Mexico", "GB": "United Kingdom", "UK": "United Kingdom",
    "IE": "Ireland", "FR": "France", "DE": "Germany", "NL": "Netherlands", "ES": "Spain", "PT": "Portugal",
    "PL": "Poland", "IL": "Israel", "IN": "India", "SG": "Singapore", "JP": "Japan", "AU": "Australia",
    "BR": "Brazil",
}  # fmt: skip
REMOTE_WORD = re.compile(r"(?i)\b(?:fully\s+)?(?:remote|distributed)\b\s*[-–:,]?\s*")


def stated_years(fact) -> int | None:
    return fact.min_years if fact is not None else None


def level_years(fact) -> int | None:
    return LEVEL_YEARS.get(fact.level) if fact is not None else None


def location(fact, current: str | None) -> str | None:
    if fact is None:
        return current
    if fact.workplace in ("hybrid", "onsite"):
        pieces = [REMOTE_WORD.sub("", p).strip(" -–:,") for p in re.split(r"[;|]", current or "")]
        return "; ".join(p for p in pieces if p) or None
    if fact.workplace == "remote" and fact.remote_countries and not places_named(current or ""):
        return "; ".join(f"Remote - {COUNTRIES.get(c, c)}" for c in fact.remote_countries)
    return current


def degree(fact, current: int | None) -> int | None:
    required = 2 if fact is not None and fact.degree_required else 0
    return max(current or 0, required) or None
