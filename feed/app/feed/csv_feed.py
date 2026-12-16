import csv
import io

COLUMNS = (
    "company", "raised", "raise filed", "days since raise", "SEC filing", "open roles", "new this week",
    "roles", "links", "locations", "pay range", "officers", "why it's a lead",
)  # fmt: skip


def money(n: float | int | None) -> str:
    if not n:
        return ""
    return f"${n / 1_000_000:.1f}M".replace(".0M", "M") if n >= 1_000_000 else f"${round(n / 1_000)}K"


def why(c: dict, niche: str) -> str:
    fresh = (
        f"{c['new_roles']} new {niche} role{'s' if c['new_roles'] != 1 else ''} this week"
        if c["new_roles"]
        else ""
    )
    raised = f"raised {money(c['raised']) or 'money'} {c['days_since_raise']} days ago"
    text = "; ".join(p for p in (raised, fresh) if p)
    return text[:1].upper() + text[1:]


def line(c: dict, niche: str) -> list:
    low, high = c["pay"]
    pay = f"{money(low)}–{money(high)}" if low and high else money(low or high)
    people = "; ".join(f"{p['name']} ({p['role']})" if p.get("role") else p["name"] for p in c["officers"])
    return [
        c["company"], money(c["raised"]), c["filed_on"].isoformat(), c["days_since_raise"], c["filing_url"],
        c["open_roles"], c["new_roles"], " | ".join(t for t, _ in c["roles"]),
        " ".join(u for _, u in c["roles"][:3] if u), " | ".join(c["locations"]), pay, people, why(c, niche),
    ]  # fmt: skip


def to_csv(companies: list[dict], niche: str) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    writer.writerows(line(c, niche) for c in companies)
    return out.getvalue()
