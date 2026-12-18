import asyncio
import random
import smtplib
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models_db import Outreach
from app.outreach.mail_outreach import build, connect
from app.outreach.queue_outreach import due, first_of

PAUSE = (45, 150)
TO_DRAFT = ("FROM_NAME", "FROM_EMAIL", "POSTAL_ADDRESS")
TO_SEND = ("SMTP_HOST", "IMAP_HOST", "MAIL_USER", "MAIL_PASSWORD", *TO_DRAFT)


def missing(settings, required: tuple[str, ...] = TO_SEND) -> list[str]:
    return [name for name in required if not getattr(settings, name)]


async def send_one(s: AsyncSession, smtp, o, settings) -> bool:
    msg = build(settings, o.email, o.subject, o.body, await first_of(s, o) if o.step else None)
    try:
        await asyncio.to_thread(smtp.send_message, msg)
    except (smtplib.SMTPException, OSError):
        o.status = "failed"
        await s.commit()
        return False
    o.status, o.sent_at, o.message_id = "sent", datetime.now(UTC), msg["Message-ID"]
    await s.commit()
    return True


async def send_due(s: AsyncSession, settings, opener=connect) -> tuple[int, int]:
    rows = await due(s, settings.DAILY_CAP)
    if not rows:
        return 0, 0
    smtp = await asyncio.to_thread(opener, settings)
    sent = 0
    try:
        for i, o in enumerate(rows):
            if i:
                await asyncio.sleep(random.uniform(*PAUSE))
            sent += await send_one(s, smtp, o, settings)
    finally:
        await asyncio.to_thread(smtp.quit)
    return sent, len(rows) - sent


async def send_test(s: AsyncSession, settings, to: str, opener=connect) -> str:
    o = await s.scalar(select(Outreach).where(Outreach.status == "draft").order_by(Outreach.id))
    if o is None:
        return "no drafts to test with; run draft first"
    smtp = await asyncio.to_thread(opener, settings)
    try:
        await asyncio.to_thread(smtp.send_message, build(settings, to, "[TEST] " + o.subject, o.body, None))
    finally:
        await asyncio.to_thread(smtp.quit)
    return f"sent draft {o.id} to {to}; nothing was marked sent"
