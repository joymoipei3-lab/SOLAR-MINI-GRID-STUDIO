"""
vision.py - Identify appliances from photos using a Claude vision model.

Needs an Anthropic API key (ANTHROPIC_API_KEY environment variable, or
entered in the app sidebar).
"""
import base64
import io
import json
import re

from PIL import Image

import appliance_db

MODEL = "claude-sonnet-5-5"

PROMPT = """You are helping size a solar mini-grid. Look at each photo and identify
the electrical appliances shown. For each distinct appliance type in a photo, give:

- "name": short common name, e.g. "LED bulb", "Refrigerator", "Ceiling fan"
- "quantity": how many of that appliance are visible (integer, at least 1)
- "power_w": rated power in watts ONLY if you can actually read it from a
  nameplate, label or sticker in the photo; otherwise null. Never guess here.
- "confidence": "high", "medium" or "low" for the identification
- "image": the number of the photo (starting at 1)

Respond with ONLY a JSON list, no explanation and no markdown fences.
If a photo has no electrical appliance, return nothing for that photo.
Example:
[{"name": "Refrigerator", "quantity": 1, "power_w": 120, "confidence": "high", "image": 1}]"""


def prepare_image(raw_bytes, max_side=1568):
    """Resize and convert to JPEG so uploads are small and consistent."""
    img = Image.open(io.BytesIO(raw_bytes))
    img = img.convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return buf.getvalue()


def parse_response(text):
    """Pull the JSON list out of the model reply (tolerates code fences)."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        return []
    return json.loads(text[start:end + 1])


def finalise(items):
    """Fill in typical watts/hours/start/surge/duty where the photo gave no nameplate value."""
    rows = []
    for it in items:
        name = str(it.get("name", "Unknown appliance")).strip()
        qty = max(1, int(it.get("quantity") or 1))
        base = appliance_db.make_row(name, qty)
        power = it.get("power_w")
        if power:
            base["power"] = float(power)
            base["source"] = "Nameplate (photo)"
        base["confidence"] = it.get("confidence", "medium")
        rows.append(base)
    return rows


def identify_appliances(images, api_key=None):
    """images: list of raw image bytes. Returns a list of appliance row dicts."""
    import anthropic  # imported here so the rest of the app works without it

    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    content = []
    for i, raw in enumerate(images, start=1):
        jpg = prepare_image(raw)
        content.append({"type": "text", "text": f"Photo {i}:"})
        content.append({
            "type": "image",
            "source": {"type": "base64", "media_type": "image/jpeg",
                       "data": base64.b64encode(jpg).decode()},
        })
    content.append({"type": "text", "text": PROMPT})

    reply = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        messages=[{"role": "user", "content": content}],
    )
    text = "".join(b.text for b in reply.content if b.type == "text")
    return finalise(parse_response(text))


def ai_explanation(results, assumptions, appliances, api_key=None, extra=None):
    """Plain-language design explanation written by the model."""
    import anthropic

    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    prompt = (
        "You are a solar engineer explaining a mini-grid design to a community "
        "leader with no technical background. Using ONLY the numbers below, explain "
        "in plain language: (1) how much energy is needed, (2) why this many panels, "
        "(3) why this battery size, (4) why this inverter size, (5) why this charge "
        "controller current. Keep it under 300 words, use short paragraphs, do not "
        "invent any numbers, and finish with two practical cautions (e.g. motor "
        "surge currents, battery type).\n\n"
        f"Appliances: {json.dumps(appliances)}\n"
        f"Assumptions: {json.dumps(assumptions)}\n"
        f"Results: {json.dumps(results)}\n"
        f"Extra context (site, reliability test, costs): {json.dumps(extra or {})}"
    )
    reply = client.messages.create(
        model=MODEL, max_tokens=900,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in reply.content if b.type == "text")


def ai_ask(question, context, api_key=None):
    """Answer a follow-up question about the current design."""
    import anthropic

    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    prompt = (
        "You are a solar mini-grid design assistant. Answer the question using ONLY the "
        "design data provided. If the data cannot answer it, say what is missing. Be concise "
        "(under 200 words), plain language, and never invent numbers.\n\n"
        f"Design data: {json.dumps(context)}\n\nQuestion: {question}"
    )
    reply = client.messages.create(
        model=MODEL, max_tokens=700,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(b.text for b in reply.content if b.type == "text")
