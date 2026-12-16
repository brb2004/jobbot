from lxml import etree

ARCHIVE = "https://www.sec.gov/Archives/edgar/data"
SOURCE = "sec_form_d"
MAX_PEOPLE = 12
PARSER = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)


def filing_url(cik: str, accession: str) -> str:
    return f"{ARCHIVE}/{int(cik)}/{accession.replace('-', '')}/"


def doc_url(cik: str, accession: str) -> str:
    return filing_url(cik, accession) + "primary_doc.xml"


def _local(*names: str) -> str:
    return "/".join(f"*[local-name()='{n}']" for n in names)


def _text(node, path: str) -> str:
    return node.xpath(f"string({path})").strip()


def _name(person) -> str:
    first, last = (_text(person, _local("relatedPersonName", part)) for part in ("firstName", "lastName"))
    name = " ".join(p for p in (first, last) if p)
    return name.title() if name.isupper() else name


def _role(person) -> str | None:
    said = _text(person, _local("relationshipClarification"))
    roles = [
        r.strip() for r in person.xpath(_local("relatedPersonRelationshipList", "relationship") + "/text()")
    ]
    return (said or ", ".join(r for r in roles if r))[:120] or None


def people(xml: bytes) -> list[dict]:
    root = etree.fromstring(xml, PARSER)
    found = []
    for person in root.xpath(f"//{_local('relatedPersonsList', 'relatedPersonInfo')}"):
        name = _name(person)
        if name and name not in {p["name"] for p in found}:
            found.append({"name": name[:200], "role": _role(person)})
    return found[:MAX_PEOPLE]
