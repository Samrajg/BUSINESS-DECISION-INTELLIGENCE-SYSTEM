import json
import re
from typing import Any
from langchain_ollama import ChatOllama
from app.config import settings


def get_local_llm(temperature: float = 0.2) -> ChatOllama:
    return ChatOllama(
        model=settings.ollama_model,
        base_url=settings.ollama_base_url,
        temperature=temperature,
    )


def invoke_llm_json(prompt: str, fallback: dict[str, Any]) -> dict[str, Any]:
    """Invoke local Ollama model and parse JSON, with safe fallback."""
    try:
        llm = get_local_llm()
        response = llm.invoke(prompt)
        text = response.content if hasattr(response, "content") else str(response)
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
    except Exception:
        pass
    return fallback
