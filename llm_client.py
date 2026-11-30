import os
import re
from typing import List, Optional

import requests


def _get_ollama_base_url() -> str:
    """Chuẩn hóa OLLAMA_URL để hỗ trợ cả dạng gốc lẫn dạng /api/chat."""
    raw = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").strip().rstrip("/")
    if raw.endswith("/api/chat"):
        raw = raw[: -len("/api/chat")]
    elif raw.endswith("/api/embed"):
        raw = raw[: -len("/api/embed")]
    return raw


def _extract_ollama_error(resp: Optional[requests.Response]) -> str:
    if resp is None:
        return ""
    detail = ""
    try:
        err_json = resp.json()
        if isinstance(err_json, dict):
            detail = str(err_json.get("error", "") or "")
    except Exception:
        detail = ""
    if not detail:
        detail = (resp.text or "").strip()
    return detail


def chat_completion(
    prompt: str,
    model_name: str,
    temperature: float = 0.8,
    system_prompt: str = "",
    num_ctx: Optional[int] = None,
) -> str:
    """Gọi Ollama /api/chat với think=False, tự động fallback khi gặp lỗi 400."""
    base_url = _get_ollama_base_url()
    chat_url = f"{base_url}/api/chat"

    if num_ctx is None:
        try:
            resolved_ctx = int(os.getenv("OLLAMA_NUM_CTX", "8192"))
        except ValueError:
            resolved_ctx = 8192
    else:
        resolved_ctx = int(num_ctx)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model_name,
        "messages": messages,
        "stream": False,
        "think": False,
        "options": {
            "temperature": float(temperature),
            "top_p": 0.85,
            "top_k": 40,
            "repeat_penalty": 1.15,
            "num_ctx": resolved_ctx,
        },
    }

    try:
        resp = requests.post(chat_url, json=payload, timeout=1200)
        for _ in range(2):
            if resp.status_code != 400:
                break
            err_detail = _extract_ollama_error(resp).lower()
            cur_ctx = payload["options"]["num_ctx"]
            if "context length" in err_detail and cur_ctx < 16384:
                payload = {
                    **payload,
                    "options": {
                        **payload["options"],
                        "num_ctx": min(16384, max(8192, cur_ctx * 2)),
                    },
                }
                resp = requests.post(chat_url, json=payload, timeout=1200)
                continue
            if "think" in payload:
                payload = {k: v for k, v in payload.items() if k != "think"}
                resp = requests.post(chat_url, json=payload, timeout=1200)
                continue
            break
        resp.raise_for_status()
    except requests.exceptions.ConnectionError as exc:
        raise RuntimeError(
            f"Không thể kết nối tới Ollama tại {chat_url}. "
            "Vui lòng kiểm tra xem dịch vụ `ollama serve` đã chạy chưa."
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise RuntimeError(
            "Quá thời gian chờ phản hồi từ Ollama (timeout 1200s). "
            "Hãy thử lại hoặc chọn model nhẹ hơn."
        ) from exc
    except requests.exceptions.HTTPError as exc:
        detail = _extract_ollama_error(exc.response)
        msg = f"Lỗi khi gọi Ollama API: {exc}"
        if detail:
            msg += f" | Chi tiết từ Ollama: {detail}"
        raise RuntimeError(msg) from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"Lỗi khi gọi Ollama API: {exc}") from exc

    data = resp.json()
    text = data.get("message", {}).get("content", "")
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    return text


def get_embedding(text: str, embed_model: str = "bge-m3") -> Optional[List[float]]:
    """Gọi Ollama /api/embed để lấy vector embedding. Trả về None nếu lỗi để fallback an toàn."""
    if not text or not text.strip():
        return None

    base_url = _get_ollama_base_url()
    embed_url = f"{base_url}/api/embed"
    payload = {
        "model": embed_model,
        "input": text,
        "keep_alive": 0,
    }

    try:
        resp = requests.post(embed_url, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        embeddings = data.get("embeddings")
        if isinstance(embeddings, list) and len(embeddings) > 0:
            return embeddings[0]
        single = data.get("embedding")
        if isinstance(single, list) and len(single) > 0:
            return single
    except Exception:
        return None

    return None
