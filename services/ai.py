import json
import httpx

from config import (
    NIM_API_KEY,
    NIM_BASE_URL,
    NIM_MODEL_FAST,
    NIM_MODEL_SMART,
    OPENROUTER_API_KEY,
)

INTENT_PROMPT = """Classify the following customer message into one of these intents:
- simple_faq (hours, location, parking, general info)
- pricing (specific service costs)
- booking (wants to book/reserve)
- complaint (unhappy, problem, wants refund)
- allergy (dietary restriction, medical concern)
- unknown (can't determine from knowledge base)

Message: "{message}"

Return ONLY the intent label, nothing else."""

VALID_INTENTS = {"simple_faq", "pricing", "booking", "complaint", "allergy", "unknown"}


def route_model(intent: str) -> tuple[str | None, bool]:
    """Returns (model_name, should_escalate)."""
    if intent in ("simple_faq", "pricing"):
        return NIM_MODEL_FAST, False
    if intent in ("booking", "unknown"):
        return NIM_MODEL_SMART, False
    if intent in ("complaint", "allergy"):
        return NIM_MODEL_SMART, True
    return NIM_MODEL_FAST, False


def build_chat_messages(
    system_prompt: str,
    knowledge_base: dict,
    history: list[dict],
    user_message: str,
) -> list[dict]:
    kb_text = json.dumps(knowledge_base, indent=2) if knowledge_base else "No knowledge base available."
    system = f"{system_prompt}\n\nKnowledge base:\n{kb_text}"
    messages = [{"role": "system", "content": system}]
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_message})
    return messages


async def _call_nim(messages: list[dict], model: str) -> str:
    async with httpx.AsyncClient(timeout=45) as client:
        resp = await client.post(
            f"{NIM_BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {NIM_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "max_tokens": 512,
                "temperature": 0.7,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


async def _call_openrouter(messages: list[dict], model: str = "google/gemma-4-31b-it:free") -> str:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "max_tokens": 512,
                "temperature": 0.7,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


async def call_llm(messages: list[dict], model: str) -> str:
    if NIM_API_KEY:
        try:
            return await _call_nim(messages, model)
        except Exception:
            pass
    if OPENROUTER_API_KEY:
        return await _call_openrouter(messages)
    raise RuntimeError("No LLM API key configured. Set NIM_API_KEY or OPENROUTER_API_KEY in .env")


async def classify_intent(message: str) -> str:
    prompt = INTENT_PROMPT.format(message=message)
    messages = [{"role": "user", "content": prompt}]
    try:
        result = await call_llm(messages, NIM_MODEL_FAST)
        result = result.strip().lower().replace('"', "").replace("'", "")
        if result in VALID_INTENTS:
            return result
    except Exception:
        pass
    return "simple_faq"


async def chat(
    system_prompt: str,
    knowledge_base: dict,
    history: list[dict],
    user_message: str,
) -> tuple[str, str, bool]:
    """Returns (response_text, intent, should_escalate)."""
    msg_lower = user_message.lower()
    complaint_words = ("unhappy", "complaint", "refund", "terrible", "awful", "disgusted", "furious")
    allergy_words = ("allergy", "allergic", "intolerant", "celiac", "coeliac", "anaphyl")
    if any(w in msg_lower for w in complaint_words):
        intent = "complaint"
    elif any(w in msg_lower for w in allergy_words):
        intent = "allergy"
    else:
        intent = "simple_faq"
    model, should_escalate = route_model(intent)

    if should_escalate:
        escalation_system = (
            f"{system_prompt}\n\nKnowledge base:\n{json.dumps(knowledge_base, indent=2)}\n\n"
            "IMPORTANT: The customer appears to have a complaint or concern. "
            "Empathise with them, collect their name and contact details, "
            "and let them know a team member will follow up shortly. "
            "Do not attempt to resolve the complaint yourself."
        )
        messages = [{"role": "system", "content": escalation_system}]
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_message})
    else:
        messages = build_chat_messages(system_prompt, knowledge_base, history, user_message)

    response = await call_llm(messages, model)
    return response, intent, should_escalate
