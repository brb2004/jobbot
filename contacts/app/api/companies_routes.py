from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.api.auth_api import require_token
from app.api.people_routes import MAX_COMPANIES, PersonOut
from app.core.db_core import get_session
from app.db.models_db import Company, Person

router = APIRouter(dependencies=[Depends(require_token)])


class CompanyOut(BaseModel):
    name: str
    website: str | None
    emails: list[str]
    topics: dict[str, int]
    people: list[PersonOut]


@router.get("/companies", response_model=dict[str, CompanyOut])
async def companies(keys: str = Query(min_length=1), s=Depends(get_session)):
    wanted = list(dict.fromkeys(k for k in keys.split(",") if k))[:MAX_COMPANIES]
    found = {c.key: c for c in (await s.scalars(select(Company).where(Company.key.in_(wanted)))).all()}
    people = (await s.scalars(select(Person).where(Person.company_key.in_(found)).order_by(Person.id))).all()
    out = {
        k: CompanyOut(name=c.name, website=c.website, emails=c.emails, topics=c.topics, people=[])
        for k, c in found.items()
    }
    for p in people:
        out[p.company_key].people.append(PersonOut.model_validate(p, from_attributes=True))
    return out
