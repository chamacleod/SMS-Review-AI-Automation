from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import logging

from database import db
import sms

logger = logging.getLogger("scheduler")
_scheduler = BackgroundScheduler(timezone="UTC")


def process_pending():
    """Check for messages whose scheduled_at has passed and send them."""
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    with db() as conn:
        rows = conn.execute(
            "SELECT m.id, m.phone, m.body, m.customer_name, b.name "
            "FROM messages m JOIN businesses b ON b.id = m.business_id "
            "WHERE m.status = 'pending' AND m.scheduled_at <= ?",
            (now,),
        ).fetchall()

        for row in rows:
            success = sms.send(row["phone"], row["body"], row["name"])
            status = "sent" if success else "failed"
            sent_at = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S") if success else None
            conn.execute(
                "UPDATE messages SET status = ?, sent_at = ? WHERE id = ?",
                (status, sent_at, row["id"]),
            )
            logger.info(f"Message {row['id']} → {status} ({row['customer_name']})")


def start():
    _scheduler.add_job(process_pending, "interval", seconds=30, id="process_pending")
    _scheduler.start()
    logger.info("Scheduler started — checking every 30s")


def stop():
    _scheduler.shutdown(wait=False)
