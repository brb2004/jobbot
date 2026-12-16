import csv
import io

COLUMNS = ("agency", "website", "why we think they recruit for the niche", "niche mentions on their site", "people",
           "LinkedIn profiles", "published emails", "found by")  # fmt: skip
MIN_MENTIONS = 3


def contact_key(website: str) -> str:
    return f"agency:{website}"


def keep(agency, site: dict | None, niche: str) -> bool:
    if agency.source == "crawl":
        return True
    mentions = (site or {}).get("topics", {}).get(niche)
    return mentions is None or mentions >= MIN_MENTIONS


def line(agency, site: dict | None, niche: str) -> list:
    site = site or {}
    people = site.get("people", [])
    mentions = site.get("topics", {}).get(niche)
    return [
        agency.name, agency.website or "", agency.evidence, "" if mentions is None else mentions,
        "; ".join(f"{p['name']} ({p['role']})" if p.get("role") else p["name"] for p in people),
        " ".join(p["profile_url"] for p in people if p.get("profile_url")), " ".join(site.get("emails", [])),
        agency.source,
    ]  # fmt: skip


def to_csv(agencies: list, sites: dict[str, dict], niche: str) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(COLUMNS)
    for a in agencies:
        site = sites.get(contact_key(a.website)) if a.website else None
        if keep(a, site, niche):
            writer.writerow(line(a, site, niche))
    return out.getvalue()
