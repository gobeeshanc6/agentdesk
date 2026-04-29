import json
import re
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from services.ai import call_llm
from config import NIM_MODEL_SMART

INTERESTING_PATHS = [
    "/services", "/pricing", "/prices", "/menu", "/about", "/contact",
    "/treatments", "/our-services", "/what-we-do", "/team", "/staff",
    "/faq", "/faqs", "/hours", "/opening-hours", "/booking", "/book",
]

EXTRACTION_PROMPT = """You are a data extraction assistant. Given the following website content for a {business_type}, extract a structured JSON object with these fields:

- business_name: string
- business_type: string
- services: array of {{"name": string, "description": string, "price": string}}
- hours: string (e.g. "Mon-Sat 9am-7pm, Sun closed")
- location: string (full address)
- phone: string
- team: array of {{"name": string, "role": string}}
- faqs: array of {{"question": string, "answer": string}} - generate 8-10 common questions customers would ask, with answers based on the website content
- policies: array of strings (cancellation, refund, allergy, etc.)

Website content:
{extracted_text}

Return ONLY valid JSON. No markdown, no explanation."""

SYSTEM_PROMPT_PROMPT = """Write a system prompt for an AI customer service assistant for {business_name}, a {business_type} located in {location}.

The assistant should:
- Be warm, friendly, and professional
- Answer questions about services, prices, availability, and hours
- Help customers book appointments when asked
- Escalate complaints, allergy concerns, and refund requests to a human
- Never make up information not in the knowledge base
- Keep responses concise (under 80 words unless the question requires detail)
- Use the business's tone (casual for a cafe, professional for a clinic)
- Never discuss competitors

Knowledge base:
{knowledge_base_json}

Write the system prompt as a single paragraph of instructions. Start with "You are the AI assistant for {business_name}..." """

SAMPLE_QUESTIONS_PROMPT = """Based on this knowledge base for {business_name} ({business_type}), generate exactly 8 realistic questions that a customer would ask. Return them as a JSON array of strings. No explanation.

Knowledge base:
{knowledge_base_json}

Return ONLY a JSON array like ["question 1", "question 2", ...]"""


async def fetch_page(url: str, timeout: int = 15) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.get(url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; AgentDesk/1.0; +https://agentdesk.io)"
            })
            if resp.status_code == 200 and "text/html" in resp.headers.get("content-type", ""):
                return resp.text
    except Exception:
        pass
    return None


def extract_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "noscript", "iframe"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text[:8000]


def find_subpages(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    base_domain = urlparse(base_url).netloc
    found = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        full = urljoin(base_url, href)
        parsed = urlparse(full)
        if parsed.netloc != base_domain:
            continue
        path = parsed.path.rstrip("/").lower()
        if any(path.endswith(p) or path.endswith(p.replace("-", "")) for p in INTERESTING_PATHS):
            found.add(full)
    return list(found)[:6]


async def scrape_website(url: str, business_type: str = "") -> dict:
    if not url.startswith("http"):
        url = "https://" + url

    homepage_html = await fetch_page(url)
    if not homepage_html:
        raise ValueError(f"Could not fetch {url}")

    all_text = extract_text(homepage_html)
    subpages = find_subpages(homepage_html, url)

    for sub_url in subpages:
        sub_html = await fetch_page(sub_url)
        if sub_html:
            all_text += f"\n\n--- Page: {sub_url} ---\n\n" + extract_text(sub_html)

    all_text = all_text[:15000]

    btype = business_type or "business"
    extraction_msg = [{"role": "user", "content": EXTRACTION_PROMPT.format(
        business_type=btype, extracted_text=all_text
    )}]
    kb_raw = await call_llm(extraction_msg, NIM_MODEL_SMART)

    kb_raw = kb_raw.strip()
    if kb_raw.startswith("```"):
        kb_raw = re.sub(r"^```\w*\n?", "", kb_raw)
        kb_raw = re.sub(r"\n?```$", "", kb_raw)

    try:
        knowledge_base = json.loads(kb_raw)
    except json.JSONDecodeError:
        knowledge_base = {
            "business_name": btype.title(),
            "business_type": btype,
            "raw_content": all_text[:3000],
            "services": [],
            "hours": "",
            "location": "",
            "phone": "",
            "team": [],
            "faqs": [],
            "policies": [],
        }

    business_name = knowledge_base.get("business_name", btype.title())
    location = knowledge_base.get("location", "")
    kb_json = json.dumps(knowledge_base, indent=2)

    sp_msg = [{"role": "user", "content": SYSTEM_PROMPT_PROMPT.format(
        business_name=business_name,
        business_type=knowledge_base.get("business_type", btype),
        location=location,
        knowledge_base_json=kb_json,
    )}]
    system_prompt = await call_llm(sp_msg, NIM_MODEL_SMART)

    sq_msg = [{"role": "user", "content": SAMPLE_QUESTIONS_PROMPT.format(
        business_name=business_name,
        business_type=knowledge_base.get("business_type", btype),
        knowledge_base_json=kb_json,
    )}]
    sq_raw = await call_llm(sq_msg, NIM_MODEL_SMART)
    try:
        sq_raw = sq_raw.strip()
        if sq_raw.startswith("```"):
            sq_raw = re.sub(r"^```\w*\n?", "", sq_raw)
            sq_raw = re.sub(r"\n?```$", "", sq_raw)
        sample_questions = json.loads(sq_raw)
    except json.JSONDecodeError:
        sample_questions = ["What services do you offer?", "What are your hours?", "Where are you located?", "How much does it cost?"]

    return {
        "business_name": business_name,
        "knowledge_base": knowledge_base,
        "system_prompt": system_prompt,
        "sample_questions": sample_questions[:10],
        "pages_scraped": 1 + len(subpages),
    }
