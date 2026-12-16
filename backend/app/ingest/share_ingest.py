from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_db import Funding
from app.services import contacts_client
from app.services.startups_services import CRAWL_DAYS, since


def latest_raises():
    return (
        select(Funding.board, Funding.company, Funding.cik, Funding.accession)
        .where(Funding.board.is_not(None), Funding.filed_on >= since(CRAWL_DAYS))
        .ext(distinct_on(Funding.board))
        .order_by(Funding.board, Funding.filed_on.desc())
    )


async def share(s: AsyncSession, client=None) -> int:
    rows = (await s.execute(latest_raises())).all()
    sent = [
        await contacts_client.track(b, {"name": n, "cik": c, "accession": a}, client) for b, n, c, a in rows
    ]
    return sum(sent)
