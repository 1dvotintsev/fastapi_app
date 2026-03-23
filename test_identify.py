import asyncio, base64, json, os
from openai import AsyncOpenAI

async def main():
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    with open("test_plant.jpg", "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()

    response = await client.chat.completions.create(
        model="gpt-4o",
        messages=[{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {
                    "url": f"data:image/jpeg;base64,{img_b64}"
                }},
                {"type": "text", "text": (
                    'Определи комнатное растение на фотографии. Верни ТОЛЬКО валидный JSON: '
                    '{"common_name": "...", "scientific_name": "...", "family": "...", '
                    '"water_interval_days": N, "light_requirement": "low|medium|bright", '
                    '"description": "краткое описание"}'
                )}
            ]
        }],
        response_format={"type": "json_object"},
    )
    
    result = json.loads(response.choices[0].message.content)
    print(json.dumps(result, ensure_ascii=False, indent=2))

asyncio.run(main())