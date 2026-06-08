import csv
import io
import logging
from datetime import datetime, timedelta

from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from database import init_db, db
from ai_message import generate_message
import scheduler

logging.basicConfig(level=logging.INFO, format="%(name)s | %(message)s")

app = FastAPI(title="ReviewPulse Demo")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
def on_startup():
    init_db()
    scheduler.start()


@app.on_event("shutdown")
def on_shutdown():
    scheduler.stop()


# ── helpers ──────────────────────────────────────────────────────────────────

def _stats():
    with db() as conn:
        total_sent    = conn.execute("SELECT COUNT(*) FROM messages WHERE status='sent'").fetchone()[0]
        total_pending = conn.execute("SELECT COUNT(*) FROM messages WHERE status='pending'").fetchone()[0]
        total_biz     = conn.execute("SELECT COUNT(*) FROM businesses").fetchone()[0]
        total_msgs    = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    return {
        "sent": total_sent,
        "pending": total_pending,
        "businesses": total_biz,
        "total": total_msgs,
        "rate": f"{int(total_sent / total_msgs * 100)}%" if total_msgs else "—",
    }


# ── routes ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    with db() as conn:
        businesses = conn.execute("SELECT * FROM businesses ORDER BY name").fetchall()
        recent_msgs = conn.execute(
            "SELECT m.*, b.name AS business_name, b.industry "
            "FROM messages m JOIN businesses b ON b.id = m.business_id "
            "ORDER BY m.created_at DESC LIMIT 20"
        ).fetchall()

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "businesses": businesses,
        "messages": recent_msgs,
        "stats": _stats(),
        "now": datetime.utcnow(),
    })


@app.get("/business/{biz_id}", response_class=HTMLResponse)
def business_detail(request: Request, biz_id: int):
    with db() as conn:
        biz = conn.execute("SELECT * FROM businesses WHERE id = ?", (biz_id,)).fetchone()
        if not biz:
            raise HTTPException(404, "Business not found")
        customers = conn.execute(
            "SELECT c.*, m.body, m.status, m.scheduled_at, m.sent_at "
            "FROM customers c "
            "LEFT JOIN messages m ON m.customer_id = c.id "
            "WHERE c.business_id = ? ORDER BY c.appointment_at DESC",
            (biz_id,),
        ).fetchall()
        biz_stats = {
            "sent":    conn.execute("SELECT COUNT(*) FROM messages WHERE business_id=? AND status='sent'",    (biz_id,)).fetchone()[0],
            "pending": conn.execute("SELECT COUNT(*) FROM messages WHERE business_id=? AND status='pending'", (biz_id,)).fetchone()[0],
        }

    return templates.TemplateResponse("business.html", {
        "request": request,
        "biz": biz,
        "customers": customers,
        "biz_stats": biz_stats,
    })


@app.post("/business/{biz_id}/upload")
async def upload_csv(biz_id: int, file: UploadFile = File(...)):
    with db() as conn:
        biz = conn.execute("SELECT * FROM businesses WHERE id = ?", (biz_id,)).fetchone()
        if not biz:
            raise HTTPException(404, "Business not found")

    content = await file.read()
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))

    added = 0
    with db() as conn:
        for row in reader:
            name    = row.get("customer_name", "").strip()
            phone   = row.get("phone", "").strip()
            service = row.get("service", "").strip()
            appt_str = row.get("appointment_datetime", "").strip()

            if not all([name, phone, service, appt_str]):
                continue

            try:
                appt_at = datetime.strptime(appt_str, "%Y-%m-%d %H:%M")
            except ValueError:
                continue

            scheduled_at = appt_at + timedelta(hours=2)

            conn.execute(
                "INSERT INTO customers (business_id, name, phone, service, appointment_at) VALUES (?,?,?,?,?)",
                (biz_id, name, phone, service, appt_at.strftime("%Y-%m-%d %H:%M:%S")),
            )
            customer_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

            body = generate_message(name, biz["name"], service, biz["review_link"])

            conn.execute(
                "INSERT INTO messages (business_id, customer_id, customer_name, phone, body, scheduled_at) "
                "VALUES (?,?,?,?,?,?)",
                (biz_id, customer_id, name, phone, body, scheduled_at.strftime("%Y-%m-%d %H:%M:%S")),
            )
            added += 1

    return RedirectResponse(f"/business/{biz_id}?uploaded={added}", status_code=303)


@app.get("/api/messages")
def api_messages(limit: int = 50):
    with db() as conn:
        rows = conn.execute(
            "SELECT m.*, b.name AS business_name FROM messages m "
            "JOIN businesses b ON b.id = m.business_id "
            "ORDER BY m.created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
