from datetime import datetime

from pydantic import BaseModel


class IssueOut(BaseModel):
    id: int
    title: str
    url: str
    repo: str
    stars: int
    language: str | None
    labels: list[str]
    comments: int
    updated_at: datetime
    have: list[str]
    missing: list[str]
