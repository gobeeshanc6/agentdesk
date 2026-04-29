"""Seed a test client into the database for development."""

from db import init_db, create_client, get_client

TEST_CLIENT_ID = "glow-salon"

KNOWLEDGE_BASE = {
    "business_name": "Glow Salon",
    "business_type": "salon",
    "services": [
        {"name": "Balayage", "description": "Hand-painted highlights for a natural sun-kissed look", "price": "From £120"},
        {"name": "Full head highlights", "description": "Classic foil highlights", "price": "£95-£130"},
        {"name": "Cut & blow dry", "description": "Wash, cut and blow dry", "price": "£45-£65"},
        {"name": "Blow dry", "description": "Wash and blow dry styling", "price": "£30"},
        {"name": "Colour refresh", "description": "Root touch-up or all-over colour", "price": "From £70"},
        {"name": "Bridal hair", "description": "Wedding day styling including trial", "price": "£200"},
        {"name": "Hair extensions", "description": "Tape-in or micro-ring extensions", "price": "From £250"},
        {"name": "Keratin treatment", "description": "Smoothing treatment for frizz-free hair", "price": "£150"},
        {"name": "Men's cut", "description": "Clipper or scissor cut", "price": "£25"},
        {"name": "Children's cut", "description": "Under 12s haircut", "price": "£18"},
        {"name": "Olaplex treatment", "description": "Bond-building deep treatment", "price": "£35 (add-on)"},
        {"name": "Scalp treatment", "description": "Deep cleansing scalp therapy", "price": "£40"},
    ],
    "hours": "Monday-Saturday 9am-7pm, Sunday closed",
    "location": "42 Electric Avenue, Brixton, London SW9 8JP",
    "phone": "020 7946 0123",
    "team": [
        {"name": "Jade", "role": "Senior colourist - balayage specialist"},
        {"name": "Marcus", "role": "Senior stylist - cutting specialist"},
        {"name": "Priya", "role": "Stylist - bridal and extensions"},
        {"name": "Liam", "role": "Junior stylist"},
    ],
    "faqs": [
        {"question": "How much is a balayage?", "answer": "Balayage starts at £120 for medium length hair, going up to £150 for longer hair. Our colourist Jade specialises in balayage."},
        {"question": "Do you do wedding hair?", "answer": "Yes! Priya is our bridal specialist. Bridal packages start at £200 and include a trial session. We recommend booking at least 3 months in advance."},
        {"question": "Where are you located?", "answer": "We're at 42 Electric Avenue in Brixton, just a 2-minute walk from Brixton tube station. There's pay-and-display parking on Electric Avenue."},
        {"question": "What are your opening hours?", "answer": "We're open Monday to Saturday, 9am to 7pm. We're closed on Sundays."},
        {"question": "Can I book online?", "answer": "You can book by calling us on 020 7946 0123, or just let me know what service you'd like and I can help arrange it."},
        {"question": "Do you offer hair extensions?", "answer": "Yes, Priya does both tape-in and micro-ring extensions. Prices start from £250 depending on length and volume. A consultation is recommended first."},
        {"question": "What's your cancellation policy?", "answer": "We ask for 24 hours' notice for cancellations. Late cancellations may be charged 50% of the service price."},
        {"question": "Do you do children's haircuts?", "answer": "Yes! Children's cuts for under 12s are £18. No appointment needed on weekdays, but we recommend booking for Saturdays."},
    ],
    "policies": [
        "24-hour cancellation policy - 50% charge for late cancellations",
        "Patch test required 48 hours before any colour service",
        "Free consultation available for extensions and bridal services",
    ],
}

SYSTEM_PROMPT = (
    "You are the AI assistant for Glow Salon, a friendly and stylish hair salon "
    "in Brixton, London. You help customers with questions about services, pricing, "
    "availability, and bookings. Be warm, approachable, and enthusiastic about hair. "
    "Keep responses concise - under 80 words unless the question needs detail. "
    "If a customer wants to book, collect their preferred service, stylist (if any), "
    "date, and time, then confirm the booking. If you encounter a complaint, allergy concern, "
    "or refund request, empathise and collect their contact details so the team can follow up. "
    "Never make up information not in the knowledge base. Never discuss competitors."
)

WIDGET_CONFIG = {
    "color": "#d946ef",
    "position": "right",
    "greeting": "Hi! I'm the Glow Salon assistant. How can I help you today?",
    "quick_replies": ["Book appointment", "See prices", "Opening hours"],
    "powered_by": True,
}


def seed():
    init_db()
    existing = get_client(TEST_CLIENT_ID)
    if existing:
        print(f"Client '{TEST_CLIENT_ID}' already exists, skipping.")
        return
    create_client(
        TEST_CLIENT_ID,
        business_name="Glow Salon",
        business_type="salon",
        website_url="https://glowsalon.co.uk",
        owner_email="owner@glowsalon.co.uk",
        system_prompt=SYSTEM_PROMPT,
        knowledge_base=KNOWLEDGE_BASE,
        widget_config=WIDGET_CONFIG,
    )
    print(f"Seeded client '{TEST_CLIENT_ID}' successfully.")


if __name__ == "__main__":
    seed()
