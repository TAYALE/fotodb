import base64
import os
from pathlib import Path

from dotenv import load_dotenv
from mistralai import Mistral

load_dotenv()

_client = None


def _get_client() -> Mistral:
    global _client
    if _client is None:
        api_key = os.getenv("MISTRAL_API_KEY")
        if not api_key:
            raise ValueError("MISTRAL_API_KEY not set in environment")
        _client = Mistral(api_key=api_key)
    return _client


def _encode_image(file_path: str) -> str:
    with open(file_path, "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


def generate_description(file_path: str, model: str = "pixtral-12b-2409") -> str:
    client = _get_client()
    image_b64 = _encode_image(file_path)
    ext = Path(file_path).suffix.lower().lstrip(".")
    mime = f"image/{ext if ext != 'jpg' else 'jpeg'}"

    response = client.chat.complete(
        model=model,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Describe this photo in detail. Include the subject, setting, lighting, colors, mood, and any notable elements. Keep it under 100 words.",
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{image_b64}"},
                    },
                ],
            }
        ],
    )
    return response.choices[0].message.content.strip()
