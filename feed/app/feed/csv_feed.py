import csv
import io
from urllib.parse import quote

COLUMNS = (
    "company", "careers page", "open roles", "new this week", "roles", "links", "locations", "pay range",
    "raised (if filed)", "raise filed", "SEC filing", "officers (from filing)", "likely contact", "find on LinkedIn",
    "why it's a lead",
)  # fmt: skip
CONTACTS = ((15, "Founder or CTO", '("founder" OR "CTO")'),
            (60, "VP Engineering or Head of Security", '("VP Engineering" OR "Head of Security")'))  # fmt: skip
BIGGER = ("CISO or Head of Security", '("CISO" OR "Head of Security")')
GOOGLE = "https://www.google.com/search?q="


def money(n: float | int | None) -> str:
    if not n:
        return ""
    return f"${n / 1_000_000:.1f}M".replace(".0M", "M") if n >= 1_000_000 else f"${round(n / 1_000)}K"


def likely(c: dict) -> tuple[str, str]:
    title, terms = next(((t, q) for limit, t, q in CONTACTS if c["openings"] <= limit), BIGGER)
    return title, GOOGLE + quote(f'"{c["company"]}" {terms} site:linkedin.com/in')


def why(c: dict, niche: str) -> str:
    new = c["new_roles"]
    parts = [
        f"{new} new {niche} role{'s' if new != 1 else ''} this week"
        if new
        else f"{c['open_roles']} open {niche} roles"
    ]
    if c["days_since_raise"] is not None:
        parts.insert(0, f"raised {money(c['raised']) or 'money'} {c['days_since_raise']} days ago")
    text = "; ".join(parts)
    return text[:1].upper() + text[1:]


def line(c: dict, niche: str) -> list:
    low, high = c["pay"]
    pay = f"{money(low)}–{money(high)}" if low and high else money(low or high)
    people = "; ".join(f"{p['name']} ({p['role']})" if p.get("role") else p["name"] for p in c["officers"])
    title, search = likely(c)
    filed = c["filed_on"].isoformat() if c["filed_on"] else ""
    return [
        c["company"], c["careers"] or "", c["open_roles"], c["new_roles"], " | ".join(t for t, _ in c["roles"]),
        " ".join(u for _, u in c["roles"][:3] if u), " | ".join(c["locations"]), pay, money(c["raised"]), filed,
        c["filing_url"] or "", people, "" if people else title, search, why(c, niche),
    ]  # fmt: skip


def to_csv(companies: list[dict], niche: str) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    writer.writerows(line(c, niche) for c in companies)
    return out.getvalue()
