import stripe
from fastapi import APIRouter, Request, HTTPException

from config import STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET
from services.provisioning import provision_client

router = APIRouter(prefix="/api/stripe")

stripe.api_key = STRIPE_SECRET_KEY


@router.post("/webhook")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")

    if STRIPE_WEBHOOK_SECRET and STRIPE_WEBHOOK_SECRET != "whsec_xxxxxxxxxxxx":
        try:
            event = stripe.Webhook.construct_event(payload, sig, STRIPE_WEBHOOK_SECRET)
        except stripe.error.SignatureVerificationError:
            raise HTTPException(400, "Invalid signature")
        except Exception:
            raise HTTPException(400, "Webhook error")
    else:
        import json
        event = json.loads(payload)

    event_type = event.get("type", "")

    if event_type == "checkout.session.completed":
        session = event["data"]["object"]
        metadata = session.get("metadata", {})
        preview_id = metadata.get("preview_id")
        customer_email = session.get("customer_email") or session.get("customer_details", {}).get("email", "")
        customer_id = session.get("customer", "")
        subscription_id = session.get("subscription", "")

        if not preview_id:
            return {"status": "ignored", "reason": "no preview_id in metadata"}

        try:
            client_id = provision_client(
                preview_id=preview_id,
                owner_email=customer_email,
                stripe_customer_id=customer_id,
                stripe_subscription_id=subscription_id,
            )
            return {"status": "provisioned", "client_id": client_id}
        except ValueError as e:
            return {"status": "error", "reason": str(e)}

    return {"status": "ignored", "event_type": event_type}


@router.post("/create-checkout")
async def create_checkout(request: Request):
    """Creates a Stripe Checkout session for the landing page."""
    from config import STRIPE_PRICE_ID
    data = await request.json()
    preview_id = data.get("preview_id", "")
    email = data.get("email", "")

    if not STRIPE_SECRET_KEY or STRIPE_SECRET_KEY == "sk_live_xxxxxxxxxxxx":
        return {
            "url": f"/success?preview_id={preview_id}&email={email}",
            "mode": "test",
        }

    session = stripe.checkout.Session.create(
        payment_method_types=["card"],
        line_items=[{"price": STRIPE_PRICE_ID, "quantity": 1}],
        mode="subscription",
        customer_email=email,
        metadata={"preview_id": preview_id},
        success_url="https://agentdesk.io/success?session_id={CHECKOUT_SESSION_ID}",
        cancel_url="https://agentdesk.io/?cancelled=true",
    )

    return {"url": session.url}
