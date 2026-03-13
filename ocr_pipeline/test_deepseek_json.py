# ocr_pipeline/test_deepseek_json.py

from __future__ import annotations

import base64
import json
from pathlib import Path

import requests

from ocr_pipeline.config import (
    PROJECT_ROOT,
    DEEPSEEK_OCR_MODEL,
    API_BASE_URL,
)

# Eingabebilder (so wie du sie beschrieben hast)
INPUT_IMG_DIR = PROJECT_ROOT / "data" / "input" / "img"

# Ausgabeordner für die Experimente
OUTPUT_DIR = PROJECT_ROOT / "data" / "output" / "ocr_json_experiments"

# Prompt-Varianten
MARKDOWN_PROMPT = "<|grounding|>Convert the document to markdown."

JSON_PROMPT = (
    "Du siehst eine Seite eines deutschen IHK-WiSo-Prüfungsbogens.\n"
    "Extrahiere alle Aufgaben dieser Seite und gib NUR gültiges JSON im Format\n"
    "{ \"aufgaben\": [ { \"nummer\": 1, \"situation\": \"\", "
    "\"abbildungstext\": \"\", \"aufgabentext\": \"\", \"antwortalternativen\": [] } ] } zurück.\n"
    "Regeln:\n"
    "- Wenn es einen Block 'Situation zur X. bis Y. Aufgabe' gibt, verteile den Text auf alle Aufgaben X..Y in 'situation'.\n"
    "- Wenn es einen Block 'Abbildung zur X. bis Y. Aufgabe' gibt, verteile den Text auf alle Aufgaben X..Y in 'abbildungstext'.\n"
    "- 'antwortalternativen' ist eine Liste von Strings.\n"
    "- Gib ausschließlich gültiges JSON ohne Kommentare oder Erklärungen aus."
)

# hier schnell umschalten, was du testen willst
MODE = "markdown"  # oder "json"


def encode_image(path: Path) -> str:
    data = path.read_bytes()
    return base64.b64encode(data).decode("utf-8")


def call_deepseek_ocr(image_path: Path, prompt: str) -> str:
    img_b64 = encode_image(image_path)

    payload = {
        "model": DEEPSEEK_OCR_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{img_b64}"
                        },
                    },
                    {
                        "type": "text",
                        "text": f"<image>\n{prompt}",
                    },
                ],
            }
        ],
        "temperature": 0.0,
        "max_tokens": 2048,
    }

    resp = requests.post(API_BASE_URL, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()

    # klassische OpenAI-kompatible Struktur
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as e:
        raise RuntimeError(f"Unexpected response structure: {data}") from e

    return content


def main() -> None:
    print(f"Projektwurzel: {PROJECT_ROOT}")
    print(f"Eingabebilder: {INPUT_IMG_DIR}")
    print(f"Modus: {MODE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    prompt = JSON_PROMPT if MODE == "json" else MARKDOWN_PROMPT

    for exam_dir in sorted(INPUT_IMG_DIR.iterdir()):
        if not exam_dir.is_dir():
            continue

        exam_code = exam_dir.name  # z.B. S19FKWI
        out_exam_dir = OUTPUT_DIR / exam_code
        out_exam_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n=== {exam_code} ===")

        for img_path in sorted(exam_dir.glob("page_*.png")):
            rel = img_path.relative_to(PROJECT_ROOT)
            print(f"  -> {rel}")

            try:
                text = call_deepseek_ocr(img_path, prompt)
            except Exception as e:
                print(f"     FEHLER beim OCR-Call: {e}")
                continue

            print(f"     Antwortlänge: {len(text)} Zeichen")

            # Rohtext immer speichern
            out_txt = out_exam_dir / f"{img_path.stem}_{MODE}.txt"
            out_txt.write_text(text, encoding="utf-8")

            if MODE == "json":
                # versuchen, als JSON zu parsen
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError as e:
                    print(f"     JSON-Parse FEHLER: {e}")
                else:
                    out_json = out_exam_dir / f"{img_path.stem}.json"
                    out_json.write_text(
                        json.dumps(parsed, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    print(f"     JSON-Parse OK -> {out_json.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
