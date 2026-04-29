import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id TEXT PRIMARY KEY,
    business_name TEXT NOT NULL,
    business_type TEXT,
    website_url TEXT,
    owner_email TEXT NOT NULL,
    stripe_customer_id TEXT,
    stripe_subscription_id TEXT,
    system_prompt TEXT NOT NULL,
    knowledge_base JSON NOT NULL,
    widget_config JSON DEFAULT '{}',
    email_address TEXT,
    escalation_triggers JSON DEFAULT '["complaint","allergy","refund","unknown"]',
    status TEXT DEFAULT 'active',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL REFERENCES clients(id),
    channel TEXT NOT NULL,
    visitor_id TEXT,
    visitor_name TEXT,
    visitor_email TEXT,
    status TEXT DEFAULT 'active',
    intent TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    channel TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id TEXT NOT NULL REFERENCES clients(id),
    conversation_id TEXT REFERENCES conversations(id),
    customer_name TEXT,
    customer_email TEXT,
    customer_phone TEXT,
    service TEXT,
    date TEXT,
    time TEXT,
    status TEXT DEFAULT 'confirmed',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    preview_id TEXT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT,
    website_url TEXT,
    business_name TEXT,
    status TEXT DEFAULT 'new',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS previews (
    id TEXT PRIMARY KEY,
    website_url TEXT NOT NULL,
    business_name TEXT,
    business_type TEXT,
    system_prompt TEXT,
    knowledge_base JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript(SCHEMA)


def gen_id(prefix: str = "") -> str:
    short = uuid.uuid4().hex[:8]
    return f"{prefix}{short}" if prefix else short


# --- Client helpers ---

def get_client(client_id: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
        if row is None:
            return None
        d = dict(row)
        d["knowledge_base"] = json.loads(d["knowledge_base"]) if d["knowledge_base"] else {}
        d["widget_config"] = json.loads(d["widget_config"]) if d["widget_config"] else {}
        d["escalation_triggers"] = json.loads(d["escalation_triggers"]) if d["escalation_triggers"] else []
        return d


def create_client(client_id: str, **kwargs) -> str:
    kb = kwargs.get("knowledge_base", {})
    wc = kwargs.get("widget_config", {})
    et = kwargs.get("escalation_triggers", ["complaint", "allergy", "refund", "unknown"])
    with get_db() as conn:
        conn.execute(
            """INSERT INTO clients (id, business_name, business_type, website_url,
               owner_email, system_prompt, knowledge_base, widget_config, escalation_triggers)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                client_id,
                kwargs["business_name"],
                kwargs.get("business_type", ""),
                kwargs.get("website_url", ""),
                kwargs["owner_email"],
                kwargs["system_prompt"],
                json.dumps(kb),
                json.dumps(wc),
                json.dumps(et),
            ),
        )
    return client_id


# --- Conversation helpers ---

def get_or_create_conversation(client_id: str, visitor_id: str, channel: str = "widget") -> str:
    with get_db() as conn:
        row = conn.execute(
            """SELECT id FROM conversations
               WHERE client_id = ? AND visitor_id = ? AND channel = ? AND status = 'active'
               ORDER BY created_at DESC LIMIT 1""",
            (client_id, visitor_id, channel),
        ).fetchone()
        if row:
            return row["id"]
        conv_id = gen_id("conv_")
        conn.execute(
            "INSERT INTO conversations (id, client_id, channel, visitor_id) VALUES (?, ?, ?, ?)",
            (conv_id, client_id, channel, visitor_id),
        )
        return conv_id


def get_conversation_history(conversation_id: str, limit: int = 50) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY created_at ASC LIMIT ?",
            (conversation_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def update_conversation_intent(conversation_id: str, intent: str):
    with get_db() as conn:
        conn.execute(
            "UPDATE conversations SET intent = ?, updated_at = ? WHERE id = ?",
            (intent, datetime.now(timezone.utc).isoformat(), conversation_id),
        )


def save_message(conversation_id: str, role: str, content: str, channel: str = "widget"):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, channel) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, channel),
        )


def get_daily_stats(client_id: str, date_str: str) -> dict:
    with get_db() as conn:
        convos = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND DATE(created_at) = ?",
            (client_id, date_str),
        ).fetchone()["c"]
        emails = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND channel = 'email' AND DATE(created_at) = ?",
            (client_id, date_str),
        ).fetchone()["c"]
        escalations = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent IN ('complaint','allergy') AND DATE(created_at) = ?",
            (client_id, date_str),
        ).fetchone()["c"]
        bookings = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent = 'booking' AND DATE(created_at) = ?",
            (client_id, date_str),
        ).fetchone()["c"]
        auto_rate = f"{((convos - escalations) / convos * 100):.0f}%" if convos > 0 else "N/A"
    return {"conversations": convos, "emails": emails, "escalations": escalations, "bookings": bookings, "auto_rate": auto_rate}


def get_weekly_stats(client_id: str, start_date: str, end_date: str) -> tuple[dict, list[dict]]:
    with get_db() as conn:
        convos = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND DATE(created_at) BETWEEN ? AND ?",
            (client_id, start_date, end_date),
        ).fetchone()["c"]
        emails = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND channel = 'email' AND DATE(created_at) BETWEEN ? AND ?",
            (client_id, start_date, end_date),
        ).fetchone()["c"]
        escalations = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent IN ('complaint','allergy') AND DATE(created_at) BETWEEN ? AND ?",
            (client_id, start_date, end_date),
        ).fetchone()["c"]
        bookings = conn.execute(
            "SELECT COUNT(*) as c FROM conversations WHERE client_id = ? AND intent = 'booking' AND DATE(created_at) BETWEEN ? AND ?",
            (client_id, start_date, end_date),
        ).fetchone()["c"]
        auto_rate = f"{((convos - escalations) / convos * 100):.0f}%" if convos > 0 else "N/A"

        top_q_rows = conn.execute(
            """SELECT m.content, COUNT(*) as cnt FROM messages m
               JOIN conversations c ON m.conversation_id = c.id
               WHERE c.client_id = ? AND m.role = 'user' AND DATE(m.created_at) BETWEEN ? AND ?
               GROUP BY m.content ORDER BY cnt DESC LIMIT 5""",
            (client_id, start_date, end_date),
        ).fetchall()
        top_questions = [{"question": r["content"][:80], "count": r["cnt"]} for r in top_q_rows]

    stats = {"conversations": convos, "emails": emails, "escalations": escalations, "bookings": bookings, "auto_rate": auto_rate}
    return stats, top_questions


def get_all_active_clients() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute("SELECT id, business_name, owner_email FROM clients WHERE status = 'active'").fetchall()
        return [dict(r) for r in rows]


def save_lead(preview_id: str | None, name: str, email: str, phone: str, website_url: str, business_name: str):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO leads (preview_id, name, email, phone, website_url, business_name) VALUES (?, ?, ?, ?, ?, ?)",
            (preview_id, name, email, phone, website_url, business_name),
        )


def get_visitor_conversations(client_id: str, visitor_id: str) -> list[dict]:
    with get_db() as conn:
        convs = conn.execute(
            """SELECT id, created_at FROM conversations
               WHERE client_id = ? AND visitor_id = ? ORDER BY created_at DESC""",
            (client_id, visitor_id),
        ).fetchall()
        result = []
        for conv in convs:
            msgs = conn.execute(
                "SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
                (conv["id"],),
            ).fetchall()
            result.append({
                "id": conv["id"],
                "messages": [dict(m) for m in msgs],
                "created_at": conv["created_at"],
            })
        return result
