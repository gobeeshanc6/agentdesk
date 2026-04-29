import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException

from db import get_db, gen_id
from models import ScrapeRequest, ScrapeResponse
from services.scraper import scrape_website

router = APIRouter(prefix="/api")


@router.post("/scrape", response_model=ScrapeResponse)
async def scrape(req: ScrapeRequest):
    try:
        result = await scrape_website(req.url, req.business_type)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception:
        raise HTTPException(502, "Could not scrape this website. Try entering your business details manually.")

    preview_id = gen_id("prev_")
    kb = result["knowledge_base"]
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=24)

    with get_db() as conn:
        conn.execute(
            """INSERT INTO previews (id, website_url, business_name, business_type, system_prompt, knowledge_base, created_at, expires_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                preview_id,
                req.url,
                result["business_name"],
                kb.get("business_type", req.business_type),
                result["system_prompt"],
                json.dumps(kb),
                now.isoformat(),
                expires.isoformat(),
            ),
        )

    return ScrapeResponse(
        preview_id=preview_id,
        business_name=result["business_name"],
        summary={
            "services_found": len(kb.get("services", [])),
            "prices_found": sum(1 for s in kb.get("services", []) if s.get("price")),
            "hours": kb.get("hours", "Not found"),
            "location": kb.get("location", "Not found"),
            "faqs_generated": len(kb.get("faqs", [])),
            "pages_scraped": result["pages_scraped"],
        },
        sample_questions=result["sample_questions"],
    )
