import base64
import json
import logging
import os
import re

from dotenv import load_dotenv
from mistralai import Mistral

load_dotenv()

logger = logging.getLogger("fotodb.description")

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
MODEL = os.getenv("MISTRAL_MODEL", "ministral-14b-latest")

PROMPT = (
    "Beschrijf deze foto in het Nederlands in 2-3 zinnen. Focus op het hoofdonderwerp, "
    "de omgeving en de sfeer. "
    "Geef daarnaast een lijst van KORTE onderwerpen (labels van maximaal 4 woorden, bv. "
    "'mens', 'hond', 'berg', 'kerk', 'strand') die op de foto te zien zijn. "
    "Als je een bekend herkenningspunt (landmark) herkent, neem dit op als label. "
    "Maximaal 15 onderwerpen. "
    'Antwoord ALLEEN met JSON in dit formaat: {"description": "...", "subjects": ["...", "..."]}'
)

MAX_SUBJECTS = 15
MAX_SUBJECT_LEN = 100

# Mistral vision API rejects files > 20 MB; RAW files are always skipped (FR-013)
MAX_AI_FILE_SIZE = 20 * 1024 * 1024
RAW_EXTENSIONS = {".cr2", ".cr3", ".arw", ".nef", ".dng", ".orf", ".rw2", ".pef", ".srw"}


def should_skip_description(file_path: str) -> bool:
    """True for RAW files or files > 20 MB: never sent to the vision model."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in RAW_EXTENSIONS:
        return True
    return os.path.getsize(file_path) > MAX_AI_FILE_SIZE


def _sanitize_subjects(subjects) -> list[str]:
    out = []
    for s in subjects:
        s = str(s).strip().lower()[:MAX_SUBJECT_LEN]
        if s and s not in out:
            out.append(s)
        if len(out) >= MAX_SUBJECTS:
            break
    return out


def parse_ai_response(text: str) -> tuple[str, list[str]]:
    text = text.strip().strip("`")
    if text.startswith("json"):
        text = text[4:].strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            description = str(data.get("description", "")).strip()
            subjects = _sanitize_subjects(data.get("subjects", []))
            if description or subjects:
                return description, subjects
        except (json.JSONDecodeError, AttributeError):
            pass
    # fallback: salvage fields with regex when the JSON is malformed
    desc_match = re.search(r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"', text, re.DOTALL)
    subj_match = re.search(r'"subjects"\s*:\s*\[(.*?)(?:\]|$)', text, re.DOTALL)
    description = desc_match.group(1).replace('\\"', '"').strip() if desc_match else ""
    subjects = []
    if subj_match:
        subjects = _sanitize_subjects(re.findall(r'"((?:[^"\\]|\\.)*)"', subj_match.group(1)))
    if not description:
        description = re.sub(r"```json|```", "", text).strip()
    return description, subjects


def generate_description(file_path: str) -> tuple[str, list[str]]:
    """Returns (dutch description, list of subjects) for the photo."""
    with open(file_path, "rb") as f:
        raw = f.read()
    img_b64 = base64.b64encode(raw).decode("ascii")
    logger.debug(
        "description.generate_description: API call chat.complete model=%s endpoint=/v1/chat/completions "
        "image_bytes=%d b64_chars=%d prompt_chars=%d (api key never logged)",
        MODEL, len(raw), len(img_b64), len(PROMPT),
    )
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
    content = response.choices[0].message.content
    logger.debug("description.generate_description: response received, content_chars=%d", len(content))
    return parse_ai_response(content)
