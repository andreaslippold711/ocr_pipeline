# ocr_pipeline/deepseek_client.py

from __future__ import annotations

import base64
from pathlib import Path
from typing import Optional

import requests

from ..config import API_BASE_URL, DEEPSEEK_OCR_MODEL


def _image_to_data_url(image_path: Path) -> str:
    """
    Liest ein Bild und gibt einen data:-URL-String zurück.
    """
    data = image_path.read_bytes()
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:image/png;base64,{b64}"


def ocr_image_via_api(
    image_path: Path,
    prompt: Optional[str] = None,
    timeout: int = 60,
) -> str:
    """
    Schickt eine Bildseite an das DeepSeek-OCR-Modell über die vLLM-API
    und gibt den erkannten Text zurück.
    """
    if prompt is None:
        prompt = "<image>\nExtract all text from this document page."

    data_url = _image_to_data_url(image_path)

    payload = {
        "model": DEEPSEEK_OCR_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": data_url},
                    },
                    {
                        "type": "text",
                        "text": prompt,
                    },
                ],
            }
        ],
        "temperature": 0.0,
        "max_tokens": 4096,
    }

    response = requests.post(API_BASE_URL, json=payload, timeout=timeout)
    response.raise_for_status()
    data = response.json()

    # OpenAI-kompatible Antwortstruktur
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"Unerwartetes API-Response-Format: {data}") from exc
