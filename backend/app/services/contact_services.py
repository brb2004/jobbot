import re

AT = r"\s*(?:@|[\[\(\{]\s*at\s*[\]\)\}])\s*"
DOT = r"\s*(?:\.|[\[\(\{]\s*dot\s*[\]\)\}])\s*"
EMAIL = re.compile(rf"([a-z0-9._%+-]+){AT}([a-z0-9-]+(?:{DOT}[a-z0-9-]+)+)", re.IGNORECASE)
SKIP = ("noreply", "no-reply", "example.com")


def contact_email(text: str | None) -> str | None:
    for found in EMAIL.finditer(text or ""):
        domain = re.sub(DOT, ".", found[2], flags=re.IGNORECASE)
        email = f"{found[1]}@{domain}".lower().rstrip(".")
        if not any(s in email for s in SKIP):
            return email
    return None
