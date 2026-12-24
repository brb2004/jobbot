"""Local-only email delivery to the Compose inbox. Keep normal email verification."""
import asyncio
import smtplib

from app.api.deps_api import get_mailer
from app.main import app


def deliver(message):
    with smtplib.SMTP("inbox", 1025, timeout=10) as client:
        client.send_message(message)


async def send(message):
    await asyncio.to_thread(deliver, message)


app.dependency_overrides[get_mailer] = lambda: send
