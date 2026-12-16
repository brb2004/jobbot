from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.services.contact_services import contact_email
from app.services.requirements_services import years_note as _years_note
from app.services.scoring_services import tier as _tier


class MatchOut(BaseModel):
    company: str | None = None
    location: str | None = None
    model_config = ConfigDict(from_attributes=True)
    job_id: UUID
    title: str | None
    score: float
    url: str | None = None
    detail: dict | None = None
    resume: str | None = Field(default=None, exclude=True)
    new: bool = False

    @computed_field
    @property
    def tier(self) -> str:
        return _tier(self.score)

    @computed_field
    @property
    def years_note(self) -> str | None:
        return _years_note(self.detail or {})


class StartupMatchOut(MatchOut):
    batch: str | None = None
    team_size: int | None = None
    one_liner: str | None = None
    yc_slug: str | None = None
    board: str | None = Field(default=None, exclude=True)
    description: str | None = Field(default=None, exclude=True)

    @computed_field
    @property
    def source(self) -> str:
        return "hn" if (self.board or "").startswith("hn:") else "yc"

    @computed_field
    @property
    def contact_email(self) -> str | None:
        return contact_email(self.description) if self.source == "hn" else None


class FundedMatchOut(MatchOut):
    legal_name: str | None = None
    raised: int | None = None
    filed_on: date | None = None
    officers: list[dict] = []
    board: str | None = Field(default=None, exclude=True)
    cik: str | None = Field(default=None, exclude=True)
    accession: str | None = Field(default=None, exclude=True)

    @computed_field
    @property
    def filing_url(self) -> str | None:
        if not (self.cik and self.accession):
            return None
        return f"https://www.sec.gov/Archives/edgar/data/{int(self.cik)}/{self.accession.replace('-', '')}/"
