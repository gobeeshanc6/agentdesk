import json
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from db import get_db
from models import PreviewChatRequest, PreviewChatResponse, PreviewUpdateRequest
from services.ai import call_llm, classify_intent, route_model

router = APIRouter(prefix="/api/preview")


def _get_preview(preview_id: str) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM previews WHERE id = ?", (preview_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Preview not found")
    d = dict(row)
    now = datetime.now(timezone.utc).isoformat()
    if d["expires_at"] < now:
        raise HTTPException(410, "Preview has expired. Please start again.")
    d["knowledge_base"] = json.loads(d["knowledge_base"]) if d["knowledge_base"] else {}
    return d


@router.post("/{preview_id}/chat", response_model=PreviewChatResponse)
async def preview_chat(preview_id: str, req: PreviewChatRequest):
    preview = _get_preview(preview_id)

    kb_text = json.dumps(preview["knowledge_base"], indent=2)
    system = f"{preview['system_prompt']}\n\nKnowledge base:\n{kb_text}"

    messages = [{"role": "system", "content": system}]
    for msg in req.thread:
        messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
    messages.append({"role": "user", "content": req.message})

    intent = await classify_intent(req.message)
    model, _ = route_model(intent)

    response = await call_llm(messages, model)
    return PreviewChatResponse(response=response, intent=intent)


TONE_INSTRUCTIONS = {
    "professional": "Use a professional, polished tone. Be courteous and precise.",
    "friendly": "Use a warm, friendly tone. Be approachable and helpful.",
    "casual": "Use a relaxed, casual tone. Keep it conversational and upbeat.",
}

LENGTH_INSTRUCTIONS = {
    "concise": "Keep responses brief - under 60 words unless the question needs detail.",
    "detailed": "Give thorough, detailed responses with all relevant information.",
}

ESCALATION_INSTRUCTIONS = {
    "low": "Only escalate to a human when the customer explicitly asks for one or makes a formal complaint.",
    "medium": "Escalate complaints, allergy concerns, and refund requests to a human team member.",
    "high": "Escalate any negative sentiment, uncertainty, or complex requests to a human team member promptly.",
}


@router.post("/{preview_id}/update")
async def preview_update(preview_id: str, req: PreviewUpdateRequest):
    preview = _get_preview(preview_id)
    kb = preview["knowledge_base"]

    if req.business_name:
        kb["business_name"] = req.business_name
    if req.hours:
        kb["hours"] = req.hours
    if req.extra_info:
        kb["extra_info"] = req.extra_info
    if req.greeting:
        kb["greeting"] = req.greeting
    if req.widget_colour:
        kb["widget_colour"] = req.widget_colour

    new_sp = preview["system_prompt"]
    if req.business_name and req.business_name != preview["business_name"]:
        new_sp = new_sp.replace(preview["business_name"], req.business_name)

    if req.tone or req.response_length or req.escalation_sensitivity:
        tone = TONE_INSTRUCTIONS.get(req.tone, TONE_INSTRUCTIONS["friendly"])
        length = LENGTH_INSTRUCTIONS.get(req.response_length, LENGTH_INSTRUCTIONS["concise"])
        escalation = ESCALATION_INSTRUCTIONS.get(req.escalation_sensitivity, ESCALATION_INSTRUCTIONS["medium"])
        style_block = f"\n\nStyle: {tone} {length} {escalation}"
        if "\n\nStyle:" in new_sp:
            new_sp = new_sp[:new_sp.index("\n\nStyle:")] + style_block
        else:
            new_sp += style_block

    with get_db() as conn:
        conn.execute(
            "UPDATE previews SET knowledge_base = ?, system_prompt = ?, business_name = ? WHERE id = ?",
            (json.dumps(kb), new_sp, req.business_name or preview["business_name"], preview_id),
        )

    return {"status": "updated"}


@router.get("/{preview_id}")
async def preview_info(preview_id: str):
    preview = _get_preview(preview_id)
    kb = preview["knowledge_base"]
    return {
        "preview_id": preview_id,
        "business_name": preview["business_name"],
        "business_type": preview.get("business_type", ""),
        "website_url": preview["website_url"],
        "knowledge_base": kb,
        "summary": {
            "services_found": len(kb.get("services", [])),
            "prices_found": sum(1 for s in kb.get("services", []) if s.get("price")),
            "hours": kb.get("hours", "Not found"),
            "location": kb.get("location", "Not found"),
        },
    }
