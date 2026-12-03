"""SMTP delivery without blocking the API event loop."""

import asyncio
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings
from app.core.logging import logger


async def send_email(recipient: str, subject: str, body: str) -> bool:
    if not settings.SMTP_HOST:
        return False

    def deliver():
        message = EmailMessage()
        message["From"] = settings.EMAILS_FROM_EMAIL
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)
        context = ssl.create_default_context()
        if settings.SMTP_PORT == 465:
            connection = smtplib.SMTP_SSL(
                settings.SMTP_HOST, settings.SMTP_PORT, timeout=10, context=context
            )
        else:
            connection = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
        with connection as smtp:
            if settings.SMTP_PORT != 465:
                smtp.starttls(context=context)
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(message)

    try:
        await asyncio.to_thread(deliver)
        return True
    except Exception:
        # Do not log message bodies or recovery credentials.
        logger.warning("SMTP delivery failed")
        return False
