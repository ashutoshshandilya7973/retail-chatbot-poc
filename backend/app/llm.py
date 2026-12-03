"""Tiny LLM client (stdlib only). Returns None on any failure so callers can fall back to rules."""
import json
import logging
import urllib.request
import urllib.error

from . import config

log = logging.getLogger("chatbot.llm")


def enabled() -> bool:
    return config.LLM_PROVIDER in ("ollama", "openai")


def _post(url, payload, headers=None):

    request_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "curl/8.7.1",
        **(headers or {})
    }

    print("\n========== REQUEST DEBUG ==========")
    print("URL:", url)
    print("User-Agent:", request_headers["User-Agent"])
    print("Authorization present:", bool(request_headers.get("Authorization")))
    print("===================================\n")

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=request_headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            req, timeout=config.LLM_TIMEOUT
        ) as r:
            print("HTTP STATUS:", r.status)
            return json.loads(r.read().decode("utf-8"))

    except urllib.error.HTTPError as e:
        print("HTTP ERROR:", e.code)
        print("RESPONSE:", e.read().decode("utf-8", errors="replace"))
        raise

def chat(messages, json_mode=False, temperature=0.0, max_tokens=500):

    print("\n========== CHAT DEBUG ==========")

    print("LLM Enabled:", enabled())
    print("LLM Provider:", config.LLM_PROVIDER)
    print("LLM Base URL:", config.LLM_BASE_URL)
    print("LLM Model:", config.LLM_MODEL)

    print("API Key Configured:", bool(config.LLM_API_KEY))
    print("API Key Length:", len(config.LLM_API_KEY.strip()))

    print("Messages:", json.dumps(messages, indent=2))
    print("JSON Mode:", json_mode)
    print("Temperature:", temperature)
    print("Max Tokens:", max_tokens)

    if not enabled():
        print("LLM is disabled. Returning None.")
        return None

    try:
        if config.LLM_PROVIDER == "ollama":
            print("Using Ollama provider")

            payload = {
                "model": config.OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }

            if json_mode:
                payload["format"] = "json"

            return _post(
                f"{config.OLLAMA_URL}/api/chat",
                payload
            )["message"]["content"].strip()

        print("Using OpenAI-compatible provider")

        payload = {
            "model": config.LLM_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        url = f"{config.LLM_BASE_URL}/chat/completions"

        headers = {
            "Authorization": f"Bearer {config.LLM_API_KEY}"
        }

        print("Final API URL:", url)
        print("Authorization header created:", bool(headers["Authorization"]))
        print("Sending request to API...")

        data = _post(url, payload, headers)

        print("API Response received successfully")
        print("========== END CHAT DEBUG ==========")

        return data["choices"][0]["message"]["content"].strip()

    except Exception as e:
        print("========== LLM ERROR ==========")
        print("Error Type:", type(e).__name__)
        print("Error Message:", str(e))
        print("========== END ERROR ==========")

        log.warning("LLM call failed: %s", e)
        return None