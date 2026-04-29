import asyncio

from fastapi import APIRouter, HTTPException

from db import get_client, get_or_create_conversation, get_conversation_history, save_message, get_visitor_conversations, update_conversation_intent
from models import WidgetChatRequest, WidgetChatResponse, WidgetConfigResponse, HistoryResponse, ConversationThread, ConversationMessage
from services.ai import chat
from services.notifications import notify_new_conversation, notify_escalation, notify_booking_lead

router = APIRouter(prefix="/api/widget")


@router.get("/{client_id}/config", response_model=WidgetConfigResponse)
async def widget_config(client_id: str):
    client = get_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    wc = client.get("widget_config", {})
    return WidgetConfigResponse(
        color=wc.get("color", "#6366f1"),
        position=wc.get("position", "right"),
        greeting=wc.get("greeting", f"Hi! I'm the {client['business_name']} assistant. How can I help?"),
        quick_replies=wc.get("quick_replies", []),
        powered_by=wc.get("powered_by", True),
        business_name=client["business_name"],
    )


@router.post("/{client_id}/chat", response_model=WidgetChatResponse)
async def widget_chat(client_id: str, req: WidgetChatRequest):
    client = get_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    if client["status"] != "active":
        raise HTTPException(403, "This chat is currently unavailable")

    is_new = req.thread_id is None
    conv_id = req.thread_id or get_or_create_conversation(client_id, req.visitor_id)
    history = get_conversation_history(conv_id)

    save_message(conv_id, "user", req.message)

    try:
        response_text, intent, should_escalate = await chat(
            system_prompt=client["system_prompt"],
            knowledge_base=client["knowledge_base"],
            history=history,
            user_message=req.message,
        )
    except Exception:
        raise HTTPException(503, "AI service temporarily unavailable. Please try again shortly.")

    save_message(conv_id, "assistant", response_text)
    update_conversation_intent(conv_id, intent)

    _send_notifications(client, is_new, intent, should_escalate, req.message, response_text, conv_id)

    return WidgetChatResponse(
        response=response_text,
        thread_id=conv_id,
        intent=intent,
    )


def _send_notifications(client: dict, is_new: bool, intent: str, should_escalate: bool, user_msg: str, ai_response: str, conv_id: str):
    owner = client.get("owner_email")
    name = client["business_name"]
    if not owner:
        return

    try:
        if should_escalate:
            convo = get_conversation_history(conv_id)
            notify_escalation(owner, name, intent, convo)
        elif intent == "booking":
            convo = get_conversation_history(conv_id)
            notify_booking_lead(owner, name, convo)
        elif is_new:
            notify_new_conversation(owner, name, user_msg, ai_response)
    except Exception as e:
        print(f"[notifications] Failed to send: {e}")


@router.get("/{client_id}/history", response_model=HistoryResponse)
async def widget_history(client_id: str, visitor_id: str):
    client = get_client(client_id)
    if not client:
        raise HTTPException(404, "Client not found")

    convs = get_visitor_conversations(client_id, visitor_id)
    threads = []
    for conv in convs:
        threads.append(ConversationThread(
            id=conv["id"],
            messages=[
                ConversationMessage(role=m["role"], content=m["content"], time=m.get("created_at"))
                for m in conv["messages"]
            ],
            created_at=conv["created_at"],
        ))
    return HistoryResponse(conversations=threads)
