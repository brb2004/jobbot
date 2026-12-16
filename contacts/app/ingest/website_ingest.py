import re
from urllib.parse import urljoin, urlparse

from lxml import etree, html

PATHS = ("", "about", "about-us", "team", "our-team", "contact", "contact-us")
TITLES = re.compile(
    r"\b(co-?founder|founder|ceo|chief executive|managing director|managing partner|principal|president|owner"
    r"|partner|director|head of)\b",
    re.IGNORECASE,
)
NAME = r"[A-Z][a-zà-ÿ'’-]+(?: [A-Z]\.)?(?: [A-Z][a-zà-ÿ'’-]+){1,2}"
NAME_ONLY = re.compile(rf"^{NAME}$")
NAME_THEN_TITLE = re.compile(rf"^({NAME})\s*[,|–—:-]\s*(.{{3,80}})$")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
JUNK_EMAIL = re.compile(
    r"(example\.|sentry|wixpress|\.(png|jpe?g|gif|svg|webp)$|noreply|no-reply)", re.IGNORECASE
)
TOPICS = {
    "security": re.compile(r"\b(cyber\w*|infosec|appsec|ciso|soc|grc|devsecops|security)\b", re.IGNORECASE)
}
ROLE_WORDS = re.compile(
    r"\b(recruiter|manager|engineer|consultant|specialist|analyst|associate|lead|team|services)\b",
    re.IGNORECASE,
)
NOT_A_NAME = {
    "Contact Us",
    "About Us",
    "Our Team",
    "Read More",
    "Learn More",
    "Get Started",
    "Privacy Policy",
}


def pages(website: str) -> list[str]:
    base = website if "//" in website else f"https://{website}"
    root = f"{urlparse(base).scheme}://{urlparse(base).netloc}/"
    return [urljoin(root, p) for p in PATHS]


def _lines(doc) -> list[str]:
    for bad in doc.xpath("//script|//style|//noscript"):
        bad.getparent().remove(bad)
    texts = (re.sub(r"\s+", " ", t).strip() for t in doc.xpath("//body//text()"))
    return [t for t in texts if 1 < len(t) < 120]


def is_name(text: str) -> bool:
    return (
        bool(NAME_ONLY.match(text))
        and text not in NOT_A_NAME
        and not TITLES.search(text)
        and not ROLE_WORDS.search(text)
    )


def people(lines: list[str]) -> list[dict]:
    found: dict[str, str] = {}
    for i, line in enumerate(lines):
        pair = NAME_THEN_TITLE.match(line)
        if pair and TITLES.search(pair[2]) and is_name(pair[1]):
            found.setdefault(pair[1], pair[2].strip())
        elif is_name(line) and i + 1 < len(lines) and TITLES.search(lines[i + 1]):
            found.setdefault(line, lines[i + 1][:80])
    return [{"name": n, "role": r[:120]} for n, r in found.items()]


def profiles(doc, page_url: str) -> dict[str, str]:
    found = {}
    for a in doc.xpath("//a[contains(@href, 'linkedin.com/in/')]"):
        label = re.sub(r"\s+", " ", a.text_content() or a.get("aria-label") or a.get("title") or "").strip()
        label = re.sub(r"(?i)^(view\s+)?|\s*(on\s+)?linkedin(\s+profile)?$", "", label).strip()
        if is_name(label):
            found[label] = urljoin(page_url, a.get("href"))[:300]
    return found


def emails(doc, text: str) -> list[str]:
    linked = [h.split(":", 1)[1].split("?")[0] for h in doc.xpath("//a[starts-with(@href, 'mailto:')]/@href")]
    found = dict.fromkeys(
        e.lower() for e in [*linked, *EMAIL.findall(text)] if EMAIL.fullmatch(e) and not JUNK_EMAIL.search(e)
    )
    return list(found)[:10]


def read(body: bytes, page_url: str) -> dict:
    try:
        doc = html.fromstring(body)
    except (etree.ParserError, ValueError):
        return {"people": [], "profiles": {}, "emails": [], "topics": {}}
    lines = _lines(doc)
    text = " ".join(lines)
    return {
        "people": people(lines),
        "profiles": profiles(doc, page_url),
        "emails": emails(doc, text),
        "topics": {t: len(r.findall(text)) for t, r in TOPICS.items()},
    }
