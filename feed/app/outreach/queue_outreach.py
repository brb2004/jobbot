from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, true, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_db import Outreach, Suppressed
from app.outreach.compose_outreach import compose, first_name, is_agency, pick_email
from app.outreach.mail_outreach import wants_out


@dataclass
class Lead:
    key: str
    agency: str
    email: str
    first: str


def lead(agency, site: dict | None) -> Lead | None:
    site = site or {}
    if not is_agency(agency, site):
        return None
    address = pick_email(site.get("emails", []), agency.website)
    return address and Lead(agency.key, agency.name, address, first_name(address, site.get("people", [])))


async def add(s: AsyncSession, who: Lead, step: int, niche: str, settings, status: str) -> None:
    subject, body = compose(step, who.agency, who.first, niche, settings.FROM_NAME, settings.POSTAL_ADDRESS)
    row = dict(agency_key=who.key, agency_name=who.agency, first_name=who.first, email=who.email, step=step,
               subject=subject, body=body, status=status)  # fmt: skip
    await s.execute(insert(Outreach).values(**row).on_conflict_do_nothing())


async def draft(s: AsyncSession, leads: list[Lead], niche: str, settings) -> int:
    known = set(await s.scalars(select(Outreach.email))) | set(await s.scalars(select(Suppressed.email)))
    fresh = {who.email: who for who in leads if who.email not in known}
    for who in fresh.values():
        await add(s, who, 0, niche, settings, "draft")
    await s.commit()
    return len(fresh)


async def clear_drafts(s: AsyncSession) -> int:
    done = await s.execute(delete(Outreach).where(Outreach.status == "draft"))
    await s.commit()
    return done.rowcount


async def approve(s: AsyncSession, skip: set[int]) -> int:
    held = Outreach.id.not_in(skip) if skip else true()
    done = await s.execute(update(Outreach).where(Outreach.status == "draft", held).values(status="approved"))
    await s.commit()
    return done.rowcount


async def follow_ups(s: AsyncSession, days: int, niche: str, settings) -> int:
    cutoff = datetime.now(UTC) - timedelta(days=days)
    firsts = (await s.scalars(
        select(Outreach).where(Outreach.step == 0, Outreach.status == "sent", Outreach.sent_at < cutoff,
                               Outreach.email.not_in(select(Outreach.email).where(Outreach.step == 1)),
                               Outreach.email.not_in(select(Suppressed.email)))
    )).all()  # fmt: skip
    for o in firsts:
        await add(s, Lead(o.agency_key, o.agency_name, o.email, o.first_name), 1, niche, settings, "approved")
    await s.commit()
    return len(firsts)


async def due(s: AsyncSession, cap: int) -> list[Outreach]:
    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    sent = await s.scalar(select(func.count()).where(Outreach.sent_at >= today))
    rows = await s.scalars(
        select(Outreach).where(Outreach.status == "approved", Outreach.email.not_in(select(Suppressed.email)))
        .order_by(Outreach.step.desc(), Outreach.id).limit(max(cap - sent, 0))
    )  # fmt: skip
    return list(rows.all())


async def first_of(s: AsyncSession, o: Outreach) -> str | None:
    return await s.scalar(select(Outreach.message_id).where(Outreach.email == o.email, Outreach.step == 0))


async def record_replies(s: AsyncSession, found: list[tuple[str, str]]) -> list[str]:
    ours = set(await s.scalars(select(Outreach.email).where(Outreach.sent_at.is_not(None))))
    done = set(await s.scalars(select(Suppressed.email)))
    new = []
    for sender, text in found:
        if sender in ours and sender not in done:
            reason = "opted_out" if wants_out(text) else "replied"
            await s.execute(insert(Suppressed).values(email=sender, reason=reason).on_conflict_do_nothing())
            await s.execute(
                update(Outreach)
                .where(Outreach.email == sender, Outreach.status == "sent")
                .values(status=reason)
            )
            done.add(sender)
            new.append(f"{sender} {reason}")
    await s.commit()
    return new
