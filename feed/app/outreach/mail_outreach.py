import email
import email.policy
import imaplib
import re
import smtplib
from datetime import date, timedelta
from email.message import EmailMessage
from email.utils import formataddr, make_msgid, parseaddr

STOP = re.compile(r"\b(stop|unsubscribe|remove me|not interested|take me off)\b", re.I)
LOOKBACK_DAYS = 14


def build(settings, to: str, subject: str, body: str, reply_to_id: str | None) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr((settings.FROM_NAME, settings.FROM_EMAIL))
    msg["To"] = to
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=settings.FROM_EMAIL.split("@")[-1])
    msg["List-Unsubscribe"] = f"<mailto:{settings.FROM_EMAIL}?subject=stop>"
    if reply_to_id:
        msg["In-Reply-To"] = msg["References"] = reply_to_id
    msg.set_content(body)
    return msg


def connect(settings) -> smtplib.SMTP:
    smtp = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=30)
    smtp.starttls()
    smtp.login(settings.MAIL_USER, settings.MAIL_PASSWORD)
    return smtp


def text_of(msg: email.message.Message) -> str:
    part = msg.get_body(("plain",)) if hasattr(msg, "get_body") else None
    return part.get_content() if part else ""


def replies(settings) -> list[tuple[str, str]]:
    since = (date.today() - timedelta(days=LOOKBACK_DAYS)).strftime("%d-%b-%Y")
    with imaplib.IMAP4_SSL(settings.IMAP_HOST) as imap:
        imap.login(settings.MAIL_USER, settings.MAIL_PASSWORD)
        imap.select("INBOX", readonly=True)
        _, ids = imap.search(None, "SINCE", since)
        found = []
        for i in ids[0].split():
            _, data = imap.fetch(i, "(BODY.PEEK[])")
            msg = email.message_from_bytes(data[0][1], policy=email.policy.default)
            found.append((parseaddr(msg["From"])[1].lower(), f"{msg['Subject']}\n{text_of(msg)}"))
        return found


def wants_out(text: str) -> bool:
    return bool(STOP.search(text))
