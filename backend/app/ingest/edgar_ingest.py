import re
from datetime import date

from lxml import etree

ARCHIVE = "https://www.sec.gov/Archives"
TECH = {"Computers", "Telecommunications", "Other Technology"}
MIN_RAISED = 500_000
PARSER = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)
INDEX_LINE = re.compile(r"^D\s{2,}(.+?)\s{2,}(\d+)\s{2,}(\d{8}|\d{4}-\d{2}-\d{2})\s{2,}(\S+)\s*$")


def index_url(day: date) -> str:
    return f"{ARCHIVE}/edgar/daily-index/{day.year}/QTR{(day.month - 1) // 3 + 1}/form.{day:%Y%m%d}.idx"


def filings(index_text: str) -> list[tuple[str, str]]:
    found = []
    for line in index_text.splitlines():
        m = INDEX_LINE.match(line)
        if m:
            found.append((m[2], m[4].rsplit("/", 1)[-1].removesuffix(".txt")))
    return found


def doc_url(cik: str, accession: str) -> str:
    return f"{ARCHIVE}/edgar/data/{int(cik)}/{accession.replace('-', '')}/primary_doc.xml"


def _text(node, path: str) -> str | None:
    found = node.xpath(f"string({path})").strip()
    return found or None


def _local(*names: str) -> str:
    return "/".join(f"*[local-name()='{n}']" for n in names)


def parse(xml: bytes) -> dict | None:
    root = etree.fromstring(xml, PARSER)
    offering = f"//{_local('offeringData')}"
    raised = _text(root, f"{offering}/{_local('offeringSalesAmounts', 'totalAmountSold')}")
    return {
        "company": (_text(root, f"//{_local('primaryIssuer', 'entityName')}") or "")[:200],
        "industry": _text(root, f"{offering}/{_local('industryGroup', 'industryGroupType')}"),
        "raised": int(float(raised)) if raised and re.fullmatch(r"[\d.]+", raised) else None,
        "amendment": _text(root, f"{offering}/{_local('typeOfFiling', 'newOrAmendment', 'isAmendment')}")
        == "true",
    }


def keep(form: dict) -> bool:
    return (
        bool(form["company"])
        and form["industry"] in TECH
        and not form["amendment"]
        and (form["raised"] or 0) >= MIN_RAISED
    )
