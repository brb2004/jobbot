from dataclasses import dataclass

SITES = {
    "indeed.com": ("https://www.indeed.com/", "https://secure.indeed.com/auth"),
    "glassdoor.com": (
        "https://www.glassdoor.com/index.htm",
        "https://www.glassdoor.com/profile/login_input.htm",
    ),
    "wellfound.com": ("https://wellfound.com/", "https://wellfound.com/login"),
    "ziprecruiter.com": ("https://www.ziprecruiter.com/", "https://www.ziprecruiter.com/login"),
    "dice.com": ("https://www.dice.com/", "https://www.dice.com/dashboard/login"),
}
TITLES = {
    "just a moment": "cloudflare",
    "attention required": "cloudflare",
    "access denied": "akamai or plain 403",
    "pardon our interruption": "imperva",
    "access to this page has been denied": "human",
    "please verify you are a human": "human",
    "security check": "unknown bot check",
    "are you a robot": "unknown bot check",
}
MARKS = {
    "captcha-delivery.com": "datadome",
    "challenges.cloudflare.com": "cloudflare",
    "px-captcha": "human",
    "_incapsula_resource": "imperva",
}
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{version} Safari/537.36"


def normal_ua(version: str) -> str:
    return UA.format(version=version)


@dataclass
class Visit:
    site: str
    url: str
    status: int | None
    title: str
    html: str
    server: str = ""
    error: str = ""


def whose_check(v: Visit) -> str | None:
    title = v.title.lower()
    for words, owner in TITLES.items():
        if words in title:
            return owner
    if v.status == 200:
        return None
    for mark, owner in MARKS.items():
        if mark in v.html:
            return owner
    if v.status in (403, 429):
        return "cloudflare" if "cloudflare" in v.server.lower() else f"plain {v.status}"
    return None


def verdict(v: Visit) -> tuple[str, str]:
    if v.error:
        return "refused", v.error
    owner = whose_check(v)
    if owner:
        return "blocks", f"{owner} (status {v.status}, title {v.title[:60]!r})"
    return "loads", f"status {v.status}, title {v.title[:60]!r}"
