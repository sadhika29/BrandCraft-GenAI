import logging
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Union

import httpx

logger = logging.getLogger(__name__)

_API_KEY: str = ""
_GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def configure(api_key: str) -> None:
    global _API_KEY
    _API_KEY = (api_key or "").strip()


class _HTTPGenerativeModel:
    """Lightweight Gemini REST client compatible with GenerativeModel interface."""

    def __init__(self, model_name: str, system_instruction: Optional[str] = None):
        self.model_name = model_name
        self.system_instruction = system_instruction

    def generate_content(
        self,
        contents: Union[str, List[Dict[str, Any]]],
        generation_config: Optional[Dict[str, Any]] = None,
    ) -> SimpleNamespace:
        if not _API_KEY:
            raise ValueError("GEMINI_API_KEY is not configured")

        if isinstance(contents, str):
            formatted_contents = [{"role": "user", "parts": [{"text": contents}]}]
        else:
            formatted_contents = []
            for item in contents:
                parts = []
                for part in item.get("parts", []):
                    parts.append({"text": part} if isinstance(part, str) else part)
                formatted_contents.append({"role": item.get("role", "user"), "parts": parts})

        payload: Dict[str, Any] = {"contents": formatted_contents}
        if self.system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": self.system_instruction}]}
        if generation_config:
            cfg: Dict[str, Any] = {}
            if "temperature" in generation_config:
                cfg["temperature"] = generation_config["temperature"]
            if "response_mime_type" in generation_config:
                cfg["responseMimeType"] = generation_config["response_mime_type"]
            if cfg:
                payload["generationConfig"] = cfg

        url = _GEMINI_ENDPOINT.format(model=self.model_name)
        with httpx.Client(timeout=30.0) as client:
            res = client.post(url, params={"key": _API_KEY}, json=payload)
            res.raise_for_status()
            data = res.json()

        candidates = data.get("candidates") or []
        if not candidates:
            raise ValueError(f"Gemini returned no candidates: {data}")
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        if not text:
            raise ValueError("Gemini returned empty text")
        return SimpleNamespace(text=text)


genai = SimpleNamespace(
    configure=configure,
    GenerativeModel=_HTTPGenerativeModel,
)
