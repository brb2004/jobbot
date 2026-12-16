import argparse
import asyncio
import secrets
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.feed_routes import digest
from app.core.db_core import SessionLocal, engine
from app.db.models_db import Customer
from app.feed.niches_feed import NICHES


async def add(s: AsyncSession, name: str, niche: str) -> tuple[int, str]:
    if niche not in (*NICHES, "*"):
        raise ValueError(f"niche must be one of {', '.join(NICHES)} or *")
    key = secrets.token_urlsafe(32)
    row = Customer(name=name, niche=niche, key_hash=digest(key))
    s.add(row)
    await s.commit()
    return row.id, key


async def revoke(s: AsyncSession, customer_id: int) -> bool:
    done = await s.execute(
        update(Customer).where(Customer.id == customer_id).values(revoked_at=datetime.now(UTC))
    )
    await s.commit()
    return done.rowcount == 1


async def main(args: argparse.Namespace) -> None:
    async with SessionLocal() as s:
        if args.command == "add":
            customer_id, key = await add(s, args.name, args.niche)
            print(
                f"customer {customer_id}: give them this URL (shown once):\n/feeds/{args.niche}.csv?key={key}"
            )
        elif args.command == "revoke":
            print("revoked" if await revoke(s, args.id) else "no such customer")
        else:
            for c in (await s.scalars(select(Customer).order_by(Customer.id))).all():
                print(c.id, c.name, c.niche, "revoked" if c.revoked_at else "active")
    await engine.dispose()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m app.customers")
    sub = p.add_subparsers(dest="command", required=True)
    new = sub.add_parser("add")
    new.add_argument("name")
    new.add_argument("niche")
    sub.add_parser("revoke").add_argument("id", type=int)
    sub.add_parser("list")
    return p


if __name__ == "__main__":
    asyncio.run(main(parser().parse_args()))
