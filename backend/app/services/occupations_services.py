"""Conservative title signals for the offline comparison. Unknown is not a veto."""

import re

from app.services.title_rules_services import title_ok

PATTERNS = {
    "commercial": r"sales engineer|solutions? engineer|pre[- ]?sales|gtm|go[ -]to[ -]market|talent|recruiting",
    "support": r"help ?desk|desktop support|it support|service desk|technical support",
    "admin": r"sysadmin|systems? admin(?:istrator|istration)?|windows admin(?:istrator)?|linux admin(?:istrator)?|it systems? engineer",
    "fullstack": r"full[- ]?stack",
    "frontend": r"front[- ]?end|ui engineer",
    "backend": r"back[- ]?end|api (?:engineer|developer)|server[- ]side",
    "systems": r"systems? engineer",
    "infra": r"devops|site reliability|sre|infrastructure|platform engineer",
    "data": r"data (?:scientist|engineer|analyst)|machine learning|ml engineer",
    "security": r"security|soc analyst",
}
RULES = {k: re.compile(rf"\b(?:{v})\b", re.I) for k, v in PATTERNS.items()}
NEIGHBORS = {
    "backend": {"fullstack"},
    "admin": {"infra", "systems", "support"},
    "frontend": {"fullstack"},
}
ADMIN_TITLES = [
    "systems administrator",
    "system administrator",
    "linux administrator",
    "windows administrator",
    "sysadmin",
    "systems admin",
    "system admin",
]


def family(title: str) -> str:
    return next((key for key, rule in RULES.items() if rule.search(title)), "unknown")


def eligible_title(title, target, include, exclude, presales=False):
    """Never broaden explicit title settings."""
    if title_ok(title, include, exclude, presales):
        return True
    return bool(
        not include
        and target == "admin"
        and family(title) == "admin"
        and title_ok(title, ADMIN_TITLES, exclude, presales)
    )


def relevance(target, actual):
    if target == actual:
        return 1.0
    if actual == "unknown":
        return 0.5
    return 0.6 if actual in NEIGHBORS.get(target, set()) else 0.0
