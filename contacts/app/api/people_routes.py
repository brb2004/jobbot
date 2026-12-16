from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from app.api.auth_api import require_token
from app.core.db_core import get_session
from app.db.models_db import Company, Person

MAX_COMPANIES = 50
router = APIRouter(dependencies=[Depends(require_token)])


class CompanyIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    website: str | None = Field(default=None, max_length=300)
    cik: str | None = Field(default=None, pattern=r"^\d{1,12}$")
    accession: str | None = Field(default=None, pattern=r"^[\d-]{10,25}$")


class PersonOut(BaseModel):
    name: str
    role: str | None
    source: str
    source_url: str
    profile_url: str | None = None


@router.put("/companies/{key}", status_code=204)
async def track(key: str, body: CompanyIn, s=Depends(get_session)) -> Response:
    if not 0 < len(key) <= 100:
        raise HTTPException(422, "company key must be 1-100 characters")
    values = body.model_dump()
    stmt = insert(Company).values(key=key, **values)
    await s.execute(stmt.on_conflict_do_update(index_elements=[Company.key], set_=values))
    await s.commit()
    return Response(status_code=204)


@router.get("/people", response_model=dict[str, list[PersonOut]])
async def people(companies: str = Query(min_length=1), s=Depends(get_session)):
    keys = list(dict.fromkeys(k for k in companies.split(",") if k))[:MAX_COMPANIES]
    rows = (await s.scalars(select(Person).where(Person.company_key.in_(keys)).order_by(Person.id))).all()
    found: dict[str, list[PersonOut]] = {k: [] for k in keys}
    for p in rows:
        found[p.company_key].append(PersonOut.model_validate(p, from_attributes=True))
    return found


@router.delete("/companies/{key}", status_code=204)
async def forget(key: str, s=Depends(get_session)) -> Response:
    await s.execute(delete(Company).where(Company.key == key))
    await s.commit()
    return Response(status_code=204)
