import json
import logging

from fastapi import HTTPException
from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)

_client: AsyncOpenAI | None = None

IDENTIFY_PROMPT = """\
Определи комнатное растение на фотографии. Верни ТОЛЬКО валидный JSON без markdown:
{
  "common_name": "обиходное название на русском",
  "scientific_name": "латинское название",
  "family": "семейство",
  "water_interval_days": 7,
  "fertilize_interval_days": 30,
  "repot_interval_months": 12,
  "light_requirement": "low | medium | bright",
  "temperature_min": 15,
  "temperature_max": 28,
  "description": "краткое описание вида, 2-3 предложения",
  "care_tips": "советы по уходу, 2-3 предложения"
}"""


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


# Public alias used by other services
get_openai_client = _get_client


async def identify_plant(image_base64: str) -> dict:
    """Send a plant image to GPT-4o for identification.

    Returns parsed species data dict.
    Raises HTTPException(502) on API or parse errors.
    """
    client = _get_client()
    try:
        response = await client.chat.completions.create(
            model="gpt-4o",
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": IDENTIFY_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}",
                            },
                        },
                    ],
                }
            ],
        )
        raw = response.choices[0].message.content
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error("GPT-4o returned invalid JSON: %s", exc)
        raise HTTPException(status_code=502, detail="OpenAI returned invalid JSON") from exc
    except Exception as exc:
        logger.error("OpenAI API error: %s", exc)
        raise HTTPException(status_code=502, detail=f"OpenAI API error: {exc}") from exc
