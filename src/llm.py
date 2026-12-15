import requests

from src import config


def generate_answer(system_prompt, user_prompt, history=None):
    if not config.API_KEY:
        raise RuntimeError("مفتاح OPENROUTER_API_KEY غير موجود في ملف .env")

    messages = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(
            {"role": item["role"], "content": item["content"]}
            for item in history[-6:]
        )
    messages.append({"role": "user", "content": user_prompt})

    headers = {
        "Authorization": f"Bearer {config.API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config.LLM_MODEL,
        "messages": messages,
        "temperature": config.TEMPERATURE,
        "max_tokens": config.MAX_TOKENS,
    }

    response = requests.post(config.LLM_URL, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    data = response.json()
    return (data["choices"][0]["message"].get("content") or "").strip()
