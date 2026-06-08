import os
import random
from dotenv import load_dotenv

load_dotenv()

_client = None


def _get_client():
    global _client
    if _client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY", "")
        if api_key and api_key != "your_anthropic_api_key_here":
            import anthropic
            _client = anthropic.Anthropic(api_key=api_key)
    return _client


FALLBACK_TEMPLATES = [
    "Hey {name}! Thanks for visiting {business} today for your {service} — hope you loved it! 🙌 If you have a sec, a quick Google review would mean the world to us: {link}",
    "Hi {name}! It was great having you at {business} for your {service}. We'd love to hear your thoughts — would you mind leaving us a review? {link} Thanks so much! 😊",
    "Hey {name}, hope your {service} at {business} was exactly what you needed! Reviews help us grow and serve you better — drop us one here if you're up for it: {link} 🌟",
    "{name}, thank you for choosing {business} for your {service} today! We'd be so grateful if you shared your experience: {link} — means a lot to the whole team.",
]


def generate_message(customer_name: str, business_name: str, service: str, review_link: str) -> str:
    client = _get_client()

    if client:
        try:
            prompt = (
                f"Write a short, friendly, personalized SMS review request for a local business. "
                f"Keep it under 160 characters, casual and warm — not salesy. "
                f"Customer name: {customer_name}. Business: {business_name}. "
                f"Service they received: {service}. Google review link: {review_link}. "
                f"Output ONLY the message text, nothing else."
            )
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=120,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text.strip()
        except Exception:
            pass

    # Fallback: smart template
    template = random.choice(FALLBACK_TEMPLATES)
    return template.format(
        name=customer_name.split()[0],
        business=business_name,
        service=service.lower(),
        link=review_link,
    )
