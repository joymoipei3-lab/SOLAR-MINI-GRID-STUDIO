"""
vision.py - Identify appliances from photos and write AI explanations using
Google Gemini (free tier available).

API key (first one found is used):
  1. the key typed in the app sidebar
  2. GEMINI_API_KEY in Streamlit secrets (Settings -> Secrets on Streamlit Cloud)
  3. GEMINI_API_KEY or GOOGLE_API_KEY environment variable
"""
import io
import json
import os
import re

from PIL import Image

import appliance_db

# Models are tried in this order until one works. If you get "model not found"
# or quota errors, check https://aistudio.google.com/rate-limit for the model
# names available to your free key and edit this list.
MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"]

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


def _get_key(api_key=None):
    """Typed key first, then the app's own secret, then environment variables."""
    if api_key and api_key != "server":
        return api_key
    try:
        import streamlit as st
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return key
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""


def server_key_available():
    """True if the app has its own key stored (secrets or environment)."""
    return bool(_get_key(None))


def _generate(contents, api_key=None):
    """Send contents to Gemini, trying each model in MODELS until one works."""
    from google import genai  # imported here so the rest of the app works without it

    key = _get_key(api_key)
    if not key:
        raise RuntimeError("No Gemini API key found. Paste one in the sidebar.")
    client = genai.Client(api_key=key)

    last_error = None
    for model in MODELS:
        try:
            reply = client.models.generate_content(model=model, contents=contents)
            return reply.text or ""
        except Exception as e:  # try the next model
            last_error = e
    raise RuntimeError(f"Gemini request failed: {last_error}")


def identify_appliances(images, api_key=None):
    """images: list of raw image bytes. Returns a list of appliance row dicts."""
    from google.genai import types

    contents = []
    for i, raw in enumerate(images, start=1):
        jpg = prepare_image(raw)
        contents.append(f"Photo {i}:")
        contents.append(types.Part.from_bytes(data=jpg, mime_type="image/jpeg"))
    contents.append(PROMPT)

    text = _generate(contents, api_key)
    return finalise(parse_response(text))


def ai_explanation(results, assumptions, appliances, api_key=None, extra=None):
    """Plain-language design explanation written by the model."""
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
    return _generate([prompt], api_key)


def ai_ask(question, context, api_key=None):
    """Answer a follow-up question about the current design."""
    prompt = (
        "You are a solar mini-grid design assistant. Answer the question using ONLY the "
        "design data provided. If the data cannot answer it, say what is missing. Be concise "
        "(under 200 words), plain language, and never invent numbers.\n\n"
        f"Design data: {json.dumps(context)}\n\nQuestion: {question}"
    )
    return _generate([prompt], api_key)
