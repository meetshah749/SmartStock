import pytest
from app.services import email_service
from app.core.config import settings


@pytest.mark.asyncio
async def test_smtp_delivery_uses_tls_and_sends_message(monkeypatch):
    calls = []
    class SMTP:
        def __init__(self, host, port, **kwargs):
            calls.append((host, port))
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def starttls(self, **kwargs): calls.append('tls')
        def login(self, user, password): calls.append('login')
        def send_message(self, message): calls.append(message['To'])
    monkeypatch.setattr(settings, 'SMTP_HOST', 'smtp.example.com')
    monkeypatch.setattr(settings, 'SMTP_PORT', 587)
    monkeypatch.setattr(settings, 'SMTP_USER', 'sender')
    monkeypatch.setattr(email_service.smtplib, 'SMTP', SMTP)
    assert await email_service.send_email('recipient@example.com', 'Verify', 'Example')
    assert calls == [('smtp.example.com', 587), 'tls', 'login', 'recipient@example.com']


@pytest.mark.asyncio
async def test_smtp_failure_is_not_reported_as_sent(monkeypatch):
    def fail(*args, **kwargs): raise OSError('unavailable')
    monkeypatch.setattr(settings, 'SMTP_HOST', 'smtp.example.com')
    monkeypatch.setattr(settings, 'SMTP_PORT', 587)
    monkeypatch.setattr(email_service.smtplib, 'SMTP', fail)
    assert not await email_service.send_email('recipient@example.com', 'Verify', 'Example')
