import json
import re

from db import get_db, create_client
from services.notifications import send_welcome_email


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug[:50]


def provision_client(preview_id: str, owner_email: str, stripe_customer_id: str = "", stripe_subscription_id: str = "") -> str:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM previews WHERE id = ?", (preview_id,)).fetchone()
    if not row:
        raise ValueError(f"Preview {preview_id} not found")

    preview = dict(row)
    kb = json.loads(preview["knowledge_base"]) if preview["knowledge_base"] else {}
    business_name = preview["business_name"] or "Business"
    client_id = slugify(business_name)

    with get_db() as conn:
        existing = conn.execute("SELECT id FROM clients WHERE id = ?", (client_id,)).fetchone()
    if existing:
        client_id = client_id + "-" + preview_id[-4:]

    create_client(
        client_id,
        business_name=business_name,
        business_type=preview.get("business_type", ""),
        website_url=preview["website_url"],
        owner_email=owner_email,
        system_prompt=preview["system_prompt"] or "",
        knowledge_base=kb,
        widget_config={
            "color": "#6366f1",
            "greeting": f"Hi! I'm the {business_name} assistant. How can I help?",
            "quick_replies": [],
            "powered_by": True,
        },
    )

    if stripe_customer_id or stripe_subscription_id:
        with get_db() as conn:
            conn.execute(
                "UPDATE clients SET stripe_customer_id = ?, stripe_subscription_id = ? WHERE id = ?",
                (stripe_customer_id, stripe_subscription_id, client_id),
            )

    with get_db() as conn:
        conn.execute("DELETE FROM previews WHERE id = ?", (preview_id,))

    send_welcome_email(owner_email, business_name, client_id)

    return client_id
