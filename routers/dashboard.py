from fastapi import APIRouter, HTTPException

from db import get_client, get_db

router = APIRouter(prefix="/api/dashboard")


@router.get("/{client_id}")
async def client_dashboard(client_id: str):
    client = get_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")

    with get_db() as conn:
        today_convos = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND DATE(created_at) = DATE('now')",
            (client_id,),
        ).fetchone()["c"]

        today_escalations = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent IN ('complaint','allergy') AND DATE(created_at) = DATE('now')",
            (client_id,),
        ).fetchone()["c"]

        today_bookings = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent = 'booking' AND DATE(created_at) = DATE('now')",
            (client_id,),
        ).fetchone()["c"]

        week_convos = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND DATE(created_at) >= DATE('now', '-7 days')",
            (client_id,),
        ).fetchone()["c"]

        week_escalations = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent IN ('complaint','allergy') AND DATE(created_at) >= DATE('now', '-7 days')",
            (client_id,),
        ).fetchone()["c"]

        week_bookings = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent = 'booking' AND DATE(created_at) >= DATE('now', '-7 days')",
            (client_id,),
        ).fetchone()["c"]

        week_auto_rate = f"{((week_convos - week_escalations) / week_convos * 100):.0f}%" if week_convos > 0 else "N/A"

        top_q_rows = conn.execute(
            """SELECT m.content, COUNT(*) as cnt FROM messages m
               JOIN conversations c ON m.conversation_id = c.id
               WHERE c.client_id = ? AND m.role = 'user' AND DATE(m.created_at) >= DATE('now', '-7 days')
               GROUP BY m.content ORDER BY cnt DESC LIMIT 5""",
            (client_id,),
        ).fetchall()

        daily_rows = conn.execute(
            """SELECT DATE(created_at) as day, COUNT(*) as cnt FROM conversations
               WHERE client_id = ? AND DATE(created_at) >= DATE('now', '-30 days')
               GROUP BY DATE(created_at) ORDER BY day""",
            (client_id,),
        ).fetchall()

        recent_convos = conn.execute(
            """SELECT c.id, c.visitor_name, c.channel, c.intent, c.status, c.created_at,
                      (SELECT content FROM messages WHERE conversation_id = c.id AND role = 'user' ORDER BY created_at ASC LIMIT 1) as first_msg
               FROM conversations c WHERE c.client_id = ?
               ORDER BY c.created_at DESC LIMIT 20""",
            (client_id,),
        ).fetchall()

    return {
        "business_name": client["business_name"],
        "today": {
            "conversations": today_convos,
            "bookings": today_bookings,
            "escalations": today_escalations,
        },
        "this_week": {
            "conversations": week_convos,
            "bookings": week_bookings,
            "escalations": week_escalations,
            "auto_resolution_rate": week_auto_rate,
            "top_questions": [{"question": r["content"][:80], "count": r["cnt"]} for r in top_q_rows],
        },
        "conversations_by_day": [{"date": r["day"], "count": r["cnt"]} for r in daily_rows],
        "recent_conversations": [
            {
                "id": r["id"],
                "visitor_name": r["visitor_name"] or "Visitor",
                "channel": r["channel"],
                "intent": r["intent"] or "unknown",
                "status": r["status"],
                "preview": r["first_msg"][:100] if r["first_msg"] else "",
                "created_at": r["created_at"],
            }
            for r in recent_convos
        ],
    }


@router.get("/{client_id}/conversation/{conv_id}")
async def conversation_detail(client_id: str, conv_id: str):
    client = get_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")

    with get_db() as conn:
        conv = conn.execute(
            "SELECT * FROM conversations WHERE id = ? AND client_id = ?",
            (conv_id, client_id),
        ).fetchone()
        if not conv:
            raise HTTPException(404, "Conversation not found")

        messages = conn.execute(
            "SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conv_id,),
        ).fetchall()

    return {
        "id": conv["id"],
        "visitor_name": conv["visitor_name"] or "Visitor",
        "channel": conv["channel"],
        "intent": conv["intent"],
        "status": conv["status"],
        "created_at": conv["created_at"],
        "messages": [dict(m) for m in messages],
    }
