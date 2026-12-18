import base64
import json
import os
import re

from dotenv import load_dotenv
from mistralai import Mistral

load_dotenv()

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
MODEL = os.getenv("MISTRAL_MODEL", "ministral-14b-latest")

PROMPT = (
    "Beschrijf deze foto in het Nederlands in 2-3 zinnen. Focus op het hoofdonderwerp, "
    "de omgeving en de sfeer. "
    "Geef daarnaast een lijst van onderwerpen die op de foto te zien zijn, bijvoorbeeld: "
    "mens, hond, kat, fiets, auto, maar ook bergen, kerk, strand. "
    "Als je een bekend herkenningspunt (landmark) herkent, neem dit dan ook op als onderwerp. "
    'Antwoord ALLEEN met JSON in dit formaat: {"description": "...", "subjects": ["...", "..."]}'
)


def parse_ai_response(text: str) -> tuple[str, list[str]]:
    text = text.strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            description = str(data.get("description", "")).strip()
            subjects = [str(s).strip().lower() for s in data.get("subjects", []) if str(s).strip()]
            if description or subjects:
                return description, subjects
        except (json.JSONDecodeError, AttributeError):
            pass
    return text, []


def generate_description(file_path: str) -> tuple[str, list[str]]:
    """Returns (dutch description, list of subjects) for the photo."""
    with open(file_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("ascii")
    client = Mistral(api_key=MISTRAL_API_KEY)
    response = client.chat.complete(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                ],
            }
        ],
    )
    return parse_ai_response(response.choices[0].message.content)
