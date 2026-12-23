import json
import time
from urllib.request import Request, urlopen
from urllib.error import URLError


MODEL_NAME = "qwen2.5:1.5b"
API_URL = "http://127.0.0.1:11434/api/chat"


def explain_payment(facts, rule_diagnosis):

    system_prompt = (
        "You are a payment operations analyst. "
        "Explain the supplied payment records clearly. "
        "Use only the supplied facts. "
        "Do not invent transaction details. "
        "Do not contradict the rule-based diagnosis. "
        "Do not recommend or execute payment actions. "
        "Write no more than three short sentences."
    )

    context = {
        "payment_facts": facts,
        "rule_diagnosis": rule_diagnosis
    }

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": json.dumps(context, default=str)
            }
        ],
        "stream": False,
        "options": {
            "temperature": 0,
            "num_ctx": 2048,
            "num_predict": 120
        }
    }

    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    start = time.perf_counter()

    try:
        with urlopen(request, timeout=90) as response:
            result = json.loads(response.read())

        if not isinstance(result, dict):
            raise ValueError("Invalid model response")

        message = result.get("message")

        if not isinstance(message, dict):
            raise ValueError("Missing model message")

        content = message.get("content")

        if not isinstance(content, str):
            raise ValueError("Invalid message content")

        explanation = content.strip()

        if not explanation:
            raise ValueError("Empty model response")

    except (URLError, TimeoutError, ValueError, KeyError) as error:
        raise RuntimeError(
            "Local AI model is unavailable"
        ) from error

    latency_ms = round(
        (time.perf_counter() - start) * 1000, 2
    )

    return {
        "explanation": explanation,
        "model": MODEL_NAME,
        "latency_ms": latency_ms
    }
