import re

NICHES = {
    "security": re.compile(
        r"\b(security|appsec|devsecops|infosec|cyber\w*|detection|incident response|threat|soc|penetration|pentest\w*"
        r"|red team|blue team|grc|vulnerability|identity and access|iam)\b",
        re.IGNORECASE,
    ),
}
NOT_THE_ROLE = re.compile(
    r"\b(clearance|guards?|sales|marketing|account (executive|manager)|business development|technician|installer"
    r"|physical security|underwriter|recruiter|social security|securities)\b",
    re.IGNORECASE,
)


def in_niche(niche: str, title: str | None) -> bool:
    return bool(title) and bool(NICHES[niche].search(title)) and not NOT_THE_ROLE.search(title)
