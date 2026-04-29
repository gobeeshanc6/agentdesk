import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, NOTIFICATION_FROM_EMAIL

STYLE = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:600px;margin:0 auto;color:#1f2937"
ACCENT = "#1e3a5f"


def send_email(to: str, subject: str, body_html: str, body_text: str | None = None):
    if not SMTP_USER or SMTP_PASSWORD == "xxxxxxxxxxxx":
        print(f"[notifications] SMTP not configured. Would send to {to}: {subject}")
        return

    msg = MIMEMultipart("alternative")
    msg["From"] = NOTIFICATION_FROM_EMAIL or SMTP_USER
    msg["To"] = to
    msg["Subject"] = subject

    if body_text:
        msg.attach(MIMEText(body_text, "plain"))
    msg.attach(MIMEText(body_html, "html"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)


def send_welcome_email(owner_email: str, business_name: str, client_id: str, api_domain: str = "api.agentdesk.io"):
    script_tag = f'<script src="https://{api_domain}/static/widget.js" data-id="{client_id}" data-color="{ACCENT}"></script>'

    html = f"""
    <div style="{STYLE}">
        <h1 style="color:{ACCENT}">Welcome to AgentDesk!</h1>
        <p>Your AI employee for <strong>{business_name}</strong> is ready.</p>
        <h2>What happens now?</h2>
        <ul>
            <li>We'll install the chat widget on your website</li>
            <li>You'll receive email notifications for new conversations, bookings, and escalations</li>
            <li>A daily digest and weekly report will be sent to this email</li>
        </ul>
        <p style="margin-top:24px;color:#6b7280;font-size:13px">Questions? Reply to this email and we'll help you out.</p>
    </div>
    """

    text = f"""Welcome to AgentDesk!

Your AI employee for {business_name} is ready.

What happens now:
- We'll install the chat widget on your website
- You'll receive email notifications for new conversations, bookings, and escalations
- A daily digest and weekly report will be sent to this email

Questions? Reply to this email.
"""

    send_email(owner_email, f"Your AI employee for {business_name} is ready", html, text)


def notify_new_conversation(owner_email: str, business_name: str, visitor_message: str, ai_response: str):
    html = f"""
    <div style="{STYLE}">
        <h2 style="color:{ACCENT}">New conversation on {business_name}</h2>
        <p>A visitor just started chatting on your website.</p>
        <div style="background:#f3f4f6;padding:16px;border-radius:8px;margin:16px 0">
            <p><strong>Customer:</strong> {visitor_message}</p>
            <p style="margin-top:8px"><strong>AI response:</strong> {ai_response}</p>
        </div>
        <p style="color:#6b7280;font-size:13px">Your AI employee handled this automatically. No action needed.</p>
    </div>
    """
    send_email(owner_email, f"New chat on {business_name}", html)


def notify_escalation(owner_email: str, business_name: str, intent: str, conversation: list[dict]):
    convo_html = ""
    for msg in conversation:
        label = "Customer" if msg["role"] == "user" else "AI"
        convo_html += f"<p><strong>{label}:</strong> {msg['content']}</p>"

    intent_label = intent.replace("_", " ").title()
    html = f"""
    <div style="{STYLE}">
        <h2 style="color:#dc2626">Escalation - {intent_label}</h2>
        <p>A conversation on <strong>{business_name}</strong> has been flagged for your attention.</p>
        <div style="background:#fef2f2;padding:16px;border-radius:8px;margin:16px 0;border-left:4px solid #dc2626">
            {convo_html}
        </div>
        <p><strong>Suggested action:</strong> Review the conversation and reach out to the customer directly.</p>
    </div>
    """

    text_lines = [f"Escalation - {intent_label} on {business_name}\n"]
    for msg in conversation:
        label = "Customer" if msg["role"] == "user" else "AI"
        text_lines.append(f"{label}: {msg['content']}")

    send_email(
        owner_email,
        f"[ACTION NEEDED] {intent_label} on {business_name}",
        html,
        "\n".join(text_lines),
    )


def notify_booking_lead(owner_email: str, business_name: str, conversation: list[dict]):
    convo_html = ""
    for msg in conversation:
        label = "Customer" if msg["role"] == "user" else "AI"
        convo_html += f"<p><strong>{label}:</strong> {msg['content']}</p>"

    html = f"""
    <div style="{STYLE}">
        <h2 style="color:{ACCENT}">Potential booking on {business_name}</h2>
        <p>A customer is interested in booking. Here's the conversation:</p>
        <div style="background:#f0f9ff;padding:16px;border-radius:8px;margin:16px 0;border-left:4px solid {ACCENT}">
            {convo_html}
        </div>
        <p style="color:#6b7280;font-size:13px">Your AI employee is handling the conversation. You may want to follow up to confirm the booking.</p>
    </div>
    """
    send_email(owner_email, f"Potential booking on {business_name}", html)


def send_daily_digest(owner_email: str, business_name: str, stats: dict):
    html = f"""
    <div style="{STYLE}">
        <h2 style="color:{ACCENT}">{business_name} - Daily digest</h2>
        <table style="width:100%;border-collapse:collapse;margin:16px 0">
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Conversations</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('conversations', 0)}</td></tr>
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Emails handled</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('emails', 0)}</td></tr>
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Bookings</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('bookings', 0)}</td></tr>
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Escalations</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('escalations', 0)}</td></tr>
            <tr><td style="padding:8px"><strong>Auto-resolved</strong></td><td style="padding:8px;text-align:right">{stats.get('auto_rate', 'N/A')}</td></tr>
        </table>
        <p style="color:#6b7280;font-size:13px">Your AI employee is working 24/7. No action needed unless you see escalations above.</p>
    </div>
    """
    send_email(owner_email, f"{business_name} - Daily digest", html)


def send_weekly_report(owner_email: str, business_name: str, stats: dict, top_questions: list[dict]):
    questions_html = ""
    for q in top_questions[:5]:
        questions_html += f"<li>{q['question']} ({q['count']} times)</li>"

    html = f"""
    <div style="{STYLE}">
        <h2 style="color:{ACCENT}">{business_name} - Weekly report</h2>
        <table style="width:100%;border-collapse:collapse;margin:16px 0">
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Total conversations</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('conversations', 0)}</td></tr>
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Emails handled</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('emails', 0)}</td></tr>
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Bookings</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('bookings', 0)}</td></tr>
            <tr><td style="padding:8px;border-bottom:1px solid #e5e7eb"><strong>Escalations</strong></td><td style="padding:8px;border-bottom:1px solid #e5e7eb;text-align:right">{stats.get('escalations', 0)}</td></tr>
            <tr><td style="padding:8px"><strong>Auto-resolution rate</strong></td><td style="padding:8px;text-align:right">{stats.get('auto_rate', 'N/A')}</td></tr>
        </table>
        <h3>Top questions this week</h3>
        <ol style="padding-left:20px">{questions_html}</ol>
        <p style="margin-top:16px;color:#6b7280;font-size:13px">Your AI employee handled {stats.get('conversations', 0)} conversations this week.</p>
    </div>
    """
    send_email(owner_email, f"{business_name} - Weekly report", html)
