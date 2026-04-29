from fastapi import APIRouter

from db import get_db

router = APIRouter(prefix="/api/admin")


@router.get("/clients")
async def list_clients():
    with get_db() as conn:
        rows = conn.execute(
            """SELECT c.id, c.business_name, c.website_url, c.owner_email, c.status, c.created_at,
                      (SELECT COUNT(*) FROM conversations WHERE client_id = c.id) as total_conversations,
                      (SELECT COUNT(*) FROM conversations WHERE client_id = c.id AND DATE(created_at) = DATE('now')) as today_conversations
               FROM clients c ORDER BY c.created_at DESC"""
        ).fetchall()
    return {"clients": [dict(r) for r in rows]}


@router.get("/leads")
async def list_leads():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM leads ORDER BY created_at DESC"
        ).fetchall()
    return {"leads": [dict(r) for r in rows]}


@router.get("/stats")
async def admin_stats():
    with get_db() as conn:
        clients = conn.execute("SELECT COUNT(*) as c FROM clients WHERE status = 'active'").fetchone()["c"]
        leads = conn.execute("SELECT COUNT(*) as c FROM leads").fetchone()["c"]
        total_convos = conn.execute("SELECT COUNT(*) as c FROM conversations").fetchone()["c"]
        today_convos = conn.execute("SELECT COUNT(*) as c FROM conversations WHERE DATE(created_at) = DATE('now')").fetchone()["c"]
        escalations = conn.execute("SELECT COUNT(*) as c FROM conversations WHERE intent IN ('complaint','allergy')").fetchone()["c"]

    return {
        "active_clients": clients,
        "total_leads": leads,
        "total_conversations": total_convos,
        "today_conversations": today_convos,
        "total_escalations": escalations,
    }
