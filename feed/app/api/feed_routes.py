import hashlib

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import select

from app.core.db_core import get_session, get_source
from app.db.models_db import Customer
from app.feed.niches_feed import NICHES
from app.leads import sheet

router = APIRouter()


def digest(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


async def customer(key: str, niche: str, s) -> Customer:
    found = await s.scalar(
        select(Customer).where(Customer.key_hash == digest(key), Customer.revoked_at.is_(None))
    )
    if found is None or found.niche not in (niche, "*"):
        raise HTTPException(401, "this feed key is not valid for that niche")
    return found


@router.get("/feeds/{niche}.csv")
async def feed(
    niche: str,
    key: str = Query(min_length=20, max_length=100),
    s=Depends(get_session),
    source=Depends(get_source),
):
    if niche not in NICHES:
        raise HTTPException(404, "unknown niche")
    await customer(key, niche, s)
    headers = {"Cache-Control": "private, max-age=3600"}
    return Response(await sheet(source, niche), media_type="text/csv; charset=utf-8", headers=headers)
