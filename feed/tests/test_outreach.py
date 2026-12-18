import smtplib
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from sqlalchemy import select, update

from app.db.models_db import Outreach, Suppressed
from app.outreach.compose_outreach import compose, first_name, pick_email
from app.outreach.mail_outreach import build, wants_out
from app.outreach.queue_outreach import Lead, approve, clear_drafts, draft, follow_ups, lead, record_replies
from app.outreach.send_outreach import TO_DRAFT, missing, send_due

SETTINGS = SimpleNamespace(
    FROM_NAME="Brayden", FROM_EMAIL="b@leads.example", POSTAL_ADDRESS="PO Box 1, Richardson TX",
    DAILY_CAP=2, SMTP_HOST="smtp", IMAP_HOST="imap", MAIL_USER="u", MAIL_PASSWORD="p",
)  # fmt: skip
SHIELD = Lead("site:shield.com", "Shield Talent", "jane@shield.com", "Jane")


class FakeSmtp:
    def __init__(self, fail: set[str] = frozenset()):
        self.sent, self.fail = [], fail

    def send_message(self, msg):
        if msg["To"] in self.fail:
            raise smtplib.SMTPRecipientsRefused({})
        self.sent.append(msg)

    def quit(self):
        pass


def test_the_email_picked_is_a_person_at_the_agency_not_a_careers_inbox():
    emails = ["careers@shield.com", "info@shield.com", "jane.doe@shield.com", "x@gmail.com"]
    assert pick_email(emails, "shield.com") == "jane.doe@shield.com"
    assert pick_email(["careers@shield.com", "info@shield.com"], "www.shield.com") == "info@shield.com"
    assert pick_email(["jobs@shield.com"], "shield.com") is None


def test_the_greeting_uses_a_name_only_when_the_email_belongs_to_that_person():
    people = [{"name": "Jane Doe"}, {"name": "Sam Lee"}]
    assert first_name("jane.doe@shield.com", people) == "Jane"
    assert first_name("info@shield.com", people) == "there"


def test_every_email_says_who_sent_it_where_they_are_and_how_to_stop():
    subject, body = compose(0, "Shield Talent", "Jane", "security", "Brayden", "PO Box 1, Richardson TX")
    assert subject == "Cybersecurity hiring leads for your clients" and "Shield Talent" not in body
    assert "half off" in body and "half off" in compose(1, "Shield Talent", "Jane", "security", "B", "A")[1]
    assert "each company" in body and "startup" not in body
    assert "$200" in body and "PO Box 1, Richardson TX" in body and 'Reply "stop"' in body
    assert compose(1, "Shield Talent", "Jane", "security", "B", "A")[0].startswith("Re: ")
    msg = build(SETTINGS, "jane@shield.com", subject, body, None)
    assert msg["List-Unsubscribe"] == "<mailto:b@leads.example?subject=stop>"


def test_stop_words_in_a_reply_count_as_opting_out():
    assert wants_out("Please remove me from your list") and wants_out("STOP")
    assert not wants_out("Sure, send the 5 rows")


def test_sending_needs_a_mailbox_and_a_postal_address():
    empty = SimpleNamespace(**{**vars(SETTINGS), "POSTAL_ADDRESS": "", "MAIL_PASSWORD": ""})
    assert missing(empty) == ["MAIL_PASSWORD", "POSTAL_ADDRESS"] and missing(SETTINGS) == []


def test_drafting_works_before_the_mailbox_password_is_set():
    no_password = SimpleNamespace(**{**vars(SETTINGS), "MAIL_PASSWORD": ""})
    assert missing(no_password, TO_DRAFT) == []


def test_list_articles_it_shops_and_staff_inboxes_are_not_leads():
    def agency(name, website="shield.com", source="search"):
        return SimpleNamespace(key="k", name=name, website=website, source=source)

    assert lead(agency("12 Best Cybersecurity Recruiters in the US"), {"emails": ["info@shield.com"]}) is None
    assert lead(agency("Home"), {"emails": ["info@shield.com"]}) is None
    assert lead(agency("Leading Cybersecurity Services in Raleigh"), {"emails": ["info@shield.com"]}) is None
    assert lead(agency("Cybersecurity Recruiting"), {"emails": ["accessibility@shield.com"]}) is None
    assert lead(agency("Cybersecurity Recruiting"), {"emails": ["careers.us@shield.com"]}) is None
    assert lead(
        agency("LT Harper"),
        {"emails": ["c@shield.com"], "people": [{"name": "Cal Burn", "role": "Senior Recruiter"}]},
    )
    assert lead(agency("TalentCo", None, "crawl"), {"emails": ["info@talentco.com"]})


def test_an_agency_without_a_usable_email_is_not_a_lead():
    agency = SimpleNamespace(key="k", name="A Recruiting", website="a.com", source="search")
    assert lead(agency, {"emails": ["jobs@a.com"]}) is None
    assert lead(agency, {"emails": ["info@a.com"]}).first == "there"


async def test_nothing_is_sent_until_the_drafts_are_approved(session):
    assert await draft(session, [SHIELD, SHIELD], "security", SETTINGS) == 1
    smtp = FakeSmtp()
    assert await send_due(session, SETTINGS, opener=lambda _: smtp) == (0, 0)
    assert await approve(session, set()) == 1
    assert await send_due(session, SETTINGS, opener=lambda _: smtp) == (1, 0)
    assert smtp.sent[0]["To"] == "jane@shield.com"
    assert await draft(session, [SHIELD], "security", SETTINGS) == 0


async def test_clearing_drafts_leaves_sent_mail_alone(session):
    await draft(session, [SHIELD], "security", SETTINGS)
    await approve(session, set())
    await draft(session, [Lead("k2", "B", "bo@b.com", "Bo")], "security", SETTINGS)
    assert await clear_drafts(session) == 1
    assert await session.scalar(select(Outreach.status)) == "approved"


async def test_skipped_drafts_stay_unapproved(session):
    other = Lead("site:b.com", "B", "bo@b.com", "Bo")
    await draft(session, [SHIELD, other], "security", SETTINGS)
    skip = await session.scalar(select(Outreach.id).where(Outreach.email == "bo@b.com"))
    assert await approve(session, {skip}) == 1


async def test_the_daily_cap_holds_and_one_failure_does_not_stop_the_rest(session, monkeypatch):
    monkeypatch.setattr("app.outreach.send_outreach.PAUSE", (0, 0))
    leads = [Lead(f"k{i}", "A", f"p{i}@a.com", "P") for i in range(3)]
    await draft(session, leads, "security", SETTINGS)
    await approve(session, set())
    smtp = FakeSmtp(fail={"p0@a.com"})
    assert await send_due(session, SETTINGS, opener=lambda _: smtp) == (1, 1)
    assert await send_due(session, SETTINGS, opener=lambda _: smtp) == (1, 0)
    assert await send_due(session, SETTINGS, opener=lambda _: smtp) == (0, 0)
    assert await session.scalar(select(Outreach.status).where(Outreach.email == "p0@a.com")) == "failed"


async def test_one_follow_up_goes_out_in_the_same_thread_after_silence(session):
    await draft(session, [SHIELD], "security", SETTINGS)
    await approve(session, set())
    await send_due(session, SETTINGS, opener=lambda _: FakeSmtp())
    week_ago = datetime.now(UTC) - timedelta(days=7)
    await session.execute(update(Outreach).values(sent_at=week_ago))
    assert await follow_ups(session, 4, "security", SETTINGS) == 1
    assert await follow_ups(session, 4, "security", SETTINGS) == 0
    smtp = FakeSmtp()
    assert await send_due(session, SETTINGS, opener=lambda _: smtp) == (1, 0)
    first = await session.scalar(select(Outreach.message_id).where(Outreach.step == 0))
    assert smtp.sent[0]["In-Reply-To"] == first and smtp.sent[0]["Subject"].startswith("Re: ")


async def test_a_reply_stops_the_sequence_and_strangers_are_ignored(session):
    await draft(session, [SHIELD], "security", SETTINGS)
    await approve(session, set())
    await send_due(session, SETTINGS, opener=lambda _: FakeSmtp())
    found = [("jane@shield.com", "Re: hi\nstop please"), ("someone@else.com", "hello")]
    assert await record_replies(session, found) == ["jane@shield.com opted_out"]
    assert await record_replies(session, found) == []
    assert await session.scalar(select(Suppressed.reason)) == "opted_out"
    await session.execute(update(Outreach).values(sent_at=datetime.now(UTC) - timedelta(days=7)))
    assert await follow_ups(session, 4, "security", SETTINGS) == 0


async def test_a_test_email_goes_only_to_the_given_address_and_changes_nothing(session):
    from app.outreach.send_outreach import send_test

    await draft(session, [SHIELD], "security", SETTINGS)
    smtp = FakeSmtp()
    note = await send_test(session, SETTINGS, "me@example.com", opener=lambda _: smtp)
    assert [m["To"] for m in smtp.sent] == ["me@example.com"] and smtp.sent[0]["Subject"].startswith(
        "[TEST] "
    )
    assert "nothing was marked sent" in note
    assert await session.scalar(select(Outreach.status)) == "draft"
