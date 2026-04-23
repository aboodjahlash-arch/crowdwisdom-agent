import requests
import logging
from config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, MODEL

logger = logging.getLogger(__name__)


def call_llm(prompt: str, system: str = "You are a helpful marketing research assistant.", max_tokens: int = 2000) -> str:
    """Call OpenRouter LLM with given prompt."""
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY is missing from .env")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/crowdwisdom-agent",
        "X-Title": "CrowdWisdom Marketing Agent",
    }

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
    }

    try:
        logger.info(f"Calling LLM with model: {MODEL}")
        response = requests.post(OPENROUTER_BASE_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        logger.info("LLM call successful")
        return content
    except requests.exceptions.RequestException as e:
        logger.error(f"LLM call failed: {e}")
        raise
