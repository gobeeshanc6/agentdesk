from fastapi import APIRouter
from pydantic import BaseModel

from db import save_lead, get_db
from services.notifications import send_email

router = APIRouter(prefix="/api/leads")

ADMIN_EMAIL = None

try:
    from config import SMTP_USER
    ADMIN_EMAIL = SMTP_USER
except Exception:
    pass


class BookCallRequest(BaseModel):
    name: str
    email: str
    phone: str = ""
    preview_id: str | None = None


@router.post("/book-call")
async def book_call(req: BookCallRequest):
    website_url = ""
    business_name = ""

    if req.preview_id:
        with get_db() as conn:
            row = conn.execute("SELECT website_url, business_name FROM previews WHERE id = ?", (req.preview_id,)).fetchone()
            if row:
                website_url = row["website_url"] or ""
                business_name = row["business_name"] or ""

    save_lead(req.preview_id, req.name, req.email, req.phone, website_url, business_name)

    first_name = req.name.split()[0] if req.name else "there"

    confirmation_html = f"""
    <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:600px;margin:0 auto;color:#1f2937">
        <h1 style="color:#1e3a5f">Thanks for trying AgentDesk, {first_name}!</h1>
        <p>We've seen how your AI employee handles questions for <strong>{business_name or 'your business'}</strong> - and we're excited to get you set up.</p>
        <h2>What happens next</h2>
        <ol style="line-height:1.8">
            <li>We'll reach out within 24 hours to schedule a quick call</li>
            <li>On the call, we'll fine-tune your AI together to get it just right</li>
            <li>We install the widget on your website for you - no code to paste</li>
            <li>You review it live, and only pay once you're happy</li>
        </ol>
        <p style="margin-top:20px">In the meantime, feel free to go back and keep testing your AI preview.</p>
        <p style="margin-top:24px;color:#6b7280;font-size:13px">Questions? Just reply to this email.<br>- Gobee, AgentDesk</p>
    </div>
    """

    confirmation_text = f"""Thanks for trying AgentDesk, {first_name}!

We've seen how your AI employee handles questions for {business_name or 'your business'} - and we're excited to get you set up.

What happens next:
1. We'll reach out within 24 hours to schedule a quick call
2. On the call, we'll fine-tune your AI together to get it just right
3. We install the widget on your website for you - no code to paste
4. You review it live, and only pay once you're happy

In the meantime, feel free to go back and keep testing your AI preview.

Questions? Just reply to this email.
- Gobee, AgentDesk
"""

    try:
        send_email(req.email, f"Your AI employee for {business_name or 'your business'} - next steps", confirmation_html, confirmation_text)
    except Exception:
        pass

    if ADMIN_EMAIL:
        admin_html = f"""
        <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:600px;margin:0 auto;color:#1f2937">
            <h2 style="color:#1e3a5f">New lead!</h2>
            <table style="border-collapse:collapse;margin:16px 0">
                <tr><td style="padding:6px 12px 6px 0;font-weight:600">Name</td><td>{req.name}</td></tr>
                <tr><td style="padding:6px 12px 6px 0;font-weight:600">Email</td><td>{req.email}</td></tr>
                <tr><td style="padding:6px 12px 6px 0;font-weight:600">Phone</td><td>{req.phone or 'Not provided'}</td></tr>
                <tr><td style="padding:6px 12px 6px 0;font-weight:600">Business</td><td>{business_name or 'Unknown'}</td></tr>
                <tr><td style="padding:6px 12px 6px 0;font-weight:600">Website</td><td>{website_url or 'Unknown'}</td></tr>
            </table>
            <p>They've already tested the AI preview. Confirmation email sent to them. Book a call ASAP.</p>
        </div>
        """
        try:
            send_email(ADMIN_EMAIL, f"New AgentDesk lead: {req.name}", admin_html)
        except Exception:
            pass

    return {"status": "booked"}
