import argparse
import asyncio
import csv
import re
import sys

from sqlalchemy import func, select

from app.core.config_core import get_settings
from app.core.db_core import SessionLocal, engine
from app.db.models_db import Agency, Outreach
from app.feed import contacts_feed
from app.feed.niches_feed import NICHES
from app.outreach.mail_outreach import replies
from app.outreach.queue_outreach import approve, clear_drafts, draft, follow_ups, lead, record_replies
from app.outreach.send_outreach import TO_DRAFT, TO_SEND, missing, send_due, send_test
from app.prospects.sheet_prospects import contact_key, keep


async def make_drafts(s, niche: str, settings) -> str:
    agencies = (await s.scalars(select(Agency))).all()
    sites = await contacts_feed.companies([contact_key(a.website) for a in agencies if a.website])
    pairs = [(a, sites.get(contact_key(a.website)) if a.website else None) for a in agencies]
    leads = [who for a, site in pairs if keep(a, site, niche) and (who := lead(a, site))]
    return f"drafts made: {await draft(s, leads, niche, settings)}  (review, then approve)"


async def review(s) -> str:
    writer = csv.writer(sys.stdout)
    writer.writerow(("id", "agency", "email", "subject", "body"))
    for o in await s.scalars(select(Outreach).where(Outreach.status == "draft").order_by(Outreach.id)):
        writer.writerow((o.id, o.agency_name, o.email, o.subject, o.body))
    return ""


async def run(s, niche: str, settings) -> str:
    news = await record_replies(s, await asyncio.to_thread(replies, settings))
    later = await follow_ups(s, settings.FOLLOW_UP_DAYS, niche, settings)
    sent, failed = await send_due(s, settings)
    lines = [f"new replies: {len(news)}  follow-ups queued: {later}  sent: {sent}  failed: {failed}", *news]
    return "\n".join(lines)


async def status(s) -> str:
    rows = await s.execute(select(Outreach.status, func.count()).group_by(Outreach.status))
    return "  ".join(f"{k}: {n}" for k, n in rows.all()) or "nothing queued yet"


async def main(args: argparse.Namespace) -> int:
    settings = get_settings()
    needs = {"draft": TO_DRAFT, "run": TO_SEND, "test": TO_SEND}.get(args.command, ())
    if args.command == "test" and not args.to:
        print("give the address to send the test to: test --to you@example.com", file=sys.stderr)
        return 1
    if gaps := missing(settings, needs):
        print("set these first: " + ", ".join(gaps), file=sys.stderr)
        return 1
    skip = {int(i) for part in args.skip for i in re.split(r"[,\s]+", part) if i}
    async with SessionLocal() as s:
        steps = {"draft": lambda: make_drafts(s, args.niche, settings), "review": lambda: review(s),
                 "approve": lambda: approve(s, skip), "clear": lambda: clear_drafts(s), "test": lambda: send_test(s, settings, args.to), "run": lambda: run(s, args.niche, settings),
                 "status": lambda: status(s)}  # fmt: skip
        result = await steps[args.command]()
    await engine.dispose()
    print(f"{args.command}: {result}" if args.command in ("approve", "clear") else result, file=sys.stderr)
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="python -m app.outreach")
    p.add_argument("command", choices=("draft", "review", "approve", "clear", "test", "run", "status"))
    p.add_argument("niche", nargs="?", default="security", choices=tuple(NICHES))
    p.add_argument("--to", default="", help="where test sends one draft")
    p.add_argument("--skip", nargs="*", default=[], help="draft ids to leave out of approve, e.g. 3,7")
    sys.exit(asyncio.run(main(p.parse_args())))
