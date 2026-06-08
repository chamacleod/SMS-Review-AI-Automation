"""
SMS module — simulated for demo purposes.
In production, swap _send_mock for _send_twilio.
"""
import logging
from datetime import datetime

logger = logging.getLogger("sms")


def send(to: str, body: str, business_name: str = "") -> bool:
    """Send (or simulate) an SMS. Returns True on success."""
    return _send_mock(to, body, business_name)


def _send_mock(to: str, body: str, business_name: str) -> bool:
    timestamp = datetime.now().strftime("%H:%M:%S")
    logger.info(
        f"[DEMO SMS] {timestamp} | To: {to} | From: {business_name}\n"
        f"  → {body}\n"
    )
    return True


def _send_twilio(to: str, body: str, business_name: str) -> bool:  # noqa: F841
    """Production Twilio send — uncomment and configure in .env to go live."""
    import os
    from twilio.rest import Client  # type: ignore

    client = Client(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"))
    client.messages.create(
        to=to,
        from_=os.getenv("TWILIO_FROM_NUMBER"),
        body=body,
    )
    return True
