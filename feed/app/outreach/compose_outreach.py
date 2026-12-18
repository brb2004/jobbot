import re

LABELS = {"security": "cybersecurity"}
SKIP = re.compile(
    r"^(no-?reply|do-?not-?reply|careers?|jobs|apply|resumes?|cv|candidates?|candidatecare|privacy|legal|billing"
    r"|support|help|accessibility|maintenance|press|media|marketing|webmaster|abuse|security|hr|payroll"
    r"|accounting|invoices?|newsletter|unsubscribe)([._-][^@]*)?@"
)
RECRUITING = re.compile(
    r"recruit|staffing|talent|headhunt|executive search|search group|search partners|placement", re.I
)
NOT_ONE_AGENCY = re.compile(
    r"\b(top|best)\b|\branked\b|\bdirectory\b|\b(agencies|firms|companies)\b|^(home|contact us|about us)$",
    re.I,
)
GENERIC = re.compile(r"^(info|hello|contact|team|admin|office|enquiries|inquiries|sales)@")
SUBJECT = "{label} hiring leads for your clients"
OPENER = """Hi {first},

I run SkillFit, a crawler that tracks over 100,000 job postings. Every month I pull each startup that posted {label} roles in the last 30 days, with the round they raised if they filed it with the SEC, the open roles with links, and who to contact.

Want 5 free rows to see if it's useful for your team? The full list is $200, delivered as a Google Sheet within 48 hours. If you pass it along to a recruiter at another firm and they buy, your next list is half off."""
FOLLOW_UP = """Hi {first},

Following up once: happy to send the 5 free {label} rows if they'd help. If you know a recruiter at another firm who'd use it, your next list is half off when they buy. If not, no worries, this is my last email."""
FOOTER = """

{name}
SkillFit · https://skillfit.dev
{address}

Reply "stop" and I won't email you again."""
STEPS = {0: OPENER, 1: FOLLOW_UP}


def is_agency(agency, site: dict) -> bool:
    if agency.source == "crawl":
        return True
    roles = " ".join(p.get("role") or "" for p in site.get("people", []))
    said = f"{agency.name} {agency.website or ''} {roles}"
    return bool(RECRUITING.search(said)) and not NOT_ONE_AGENCY.search(agency.name)


def pick_email(emails: list[str], website: str | None) -> str | None:
    usable = [e.lower() for e in emails if not SKIP.match(e.lower())]
    own = [e for e in usable if website and e.endswith("@" + website.removeprefix("www."))] or usable
    personal = [e for e in own if not GENERIC.match(e)]
    return (personal or own or [None])[0]


def first_name(email: str, people: list[dict]) -> str:
    local = email.split("@")[0]
    for p in people:
        first = p["name"].split()[0]
        if first.lower() in local:
            return first
    return "there"


def compose(step: int, agency: str, first: str, niche: str, name: str, address: str) -> tuple[str, str]:
    label = LABELS.get(niche, niche)
    subject = SUBJECT.format(label=label.capitalize(), agency=agency)
    body = STEPS[step].format(first=first, label=label, agency=agency) + FOOTER.format(
        name=name, address=address
    )
    return ("Re: " + subject if step else subject), body
