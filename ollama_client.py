"""Ollama 클라이언트 래퍼 - 모델 호출 및 응답 처리"""

import json
import time
import requests
from dataclasses import dataclass, field
from typing import Optional


OLLAMA_BASE_URL = "http://localhost:11434"

MODELS = {
    "exaone": "exaone3.5:7.8b",   # 한국어 강점
    "qwen":   "qwen2.5:7b",        # JSON 출력 안정적
    "llama":  "llama3.1:8b",       # reasoning 성능
}


@dataclass
class ModelResponse:
    model: str
    prompt_name: str
    response: str
    elapsed_sec: float
    success: bool
    error: Optional[str] = None
    parsed_json: Optional[dict] = field(default=None)


def is_ollama_running() -> bool:
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
        return r.status_code == 200
    except requests.ConnectionError:
        return False


def list_available_models() -> list[str]:
    try:
        r = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        data = r.json()
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return []


def generate(model: str, prompt: str, system: str = "", temperature: float = 0.1) -> ModelResponse:
    """단일 모델에 프롬프트를 보내고 응답을 반환한다."""
    payload = {
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": 4096,
        },
    }

    start = time.time()
    try:
        r = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json=payload,
            timeout=300,
        )
        elapsed = time.time() - start

        if r.status_code != 200:
            return ModelResponse(
                model=model, prompt_name="", response="",
                elapsed_sec=elapsed, success=False,
                error=f"HTTP {r.status_code}: {r.text[:200]}"
            )

        data = r.json()
        response_text = data.get("response", "")

        parsed = None
        stripped = response_text.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError:
                if "```json" in stripped:
                    inner = stripped.split("```json")[1].split("```")[0].strip()
                    try:
                        parsed = json.loads(inner)
                    except json.JSONDecodeError:
                        pass

        return ModelResponse(
            model=model, prompt_name="",
            response=response_text, elapsed_sec=elapsed,
            success=True, parsed_json=parsed,
        )

    except requests.Timeout:
        return ModelResponse(
            model=model, prompt_name="", response="",
            elapsed_sec=time.time() - start, success=False,
            error="Timeout (120s 초과)"
        )
    except Exception as e:
        return ModelResponse(
            model=model, prompt_name="", response="",
            elapsed_sec=time.time() - start, success=False,
            error=str(e)
        )
