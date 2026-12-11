import re
from typing import Literal

import httpx
from pydantic import BaseModel, Field, field_validator

PROMPT = """You read job postings and fill in facts. Use only what the posting says. Never guess.
- min_years: the minimum years of experience the posting asks for, as a number. Spelled-out numbers count.
  null if no number of years is stated.
- level: entry, mid, senior or staff_plus, from the title and the requirements. unknown if unclear.
- degree_required: true only if a degree is required with no "or equivalent experience" alternative.
- workplace: remote, hybrid or onsite. unknown if not stated.
- remote_countries: two-letter country codes of where a remote hire may live, only if the posting says so.
  If a remote role says where the hire must be based (in the title or text), use that country.
- evidence: up to 4 short quotes copied exactly from the posting that support your answers."""


class JobFacts(BaseModel):
    min_years: int | None = None
    level: Literal["entry", "mid", "senior", "staff_plus", "unknown"] = "unknown"
    degree_required: bool = False
    workplace: Literal["remote", "hybrid", "onsite", "unknown"] = "unknown"
    remote_countries: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)

    @field_validator("min_years")
    @classmethod
    def _sane_years(cls, v):
        return v if v is None or 0 <= v <= 20 else None

    @field_validator("remote_countries")
    @classmethod
    def _codes(cls, v):
        return sorted({c.strip().upper() for c in v if len(c.strip()) == 2})


async def extract(client: httpx.AsyncClient, url: str, model: str, posting: str) -> JobFacts:
    body = {
        "model": model, "stream": False, "think": False, "format": JobFacts.model_json_schema(),
        "options": {"temperature": 0},
        "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": posting[:12000]}],
    }  # fmt: skip
    r = await client.post(f"{url}/api/chat", json=body)
    r.raise_for_status()
    return JobFacts.model_validate_json(r.json()["message"]["content"])


def words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def invented(facts: JobFacts, posting: str) -> list[str]:
    flat = f" {words(posting)} "
    return [q for q in facts.evidence if f" {words(q.rstrip('.… '))} " not in flat]
