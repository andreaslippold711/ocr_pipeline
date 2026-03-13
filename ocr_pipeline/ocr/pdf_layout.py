# ocr_pipeline/pdf_layout.py

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List

import fitz  # PyMuPDF


@dataclass
class ImageAnchor:
    pre: str  # letzte Wörter vor dem Bild
    post: str  # erste Wörter nach dem Bild


def extract_image_anchors_for_pdf(
    pdf_path: Path,
    max_anchor_words: int = 8,
) -> List[List[ImageAnchor]]:
    """
    Liefert für jede Seite eine Liste von ImageAnchor-Objekten.

    Logik:
      - Seite als rawdict holen
      - Blockliste aufbauen (Text- und Bildblöcke in Lesereihenfolge)
      - Für jeden Bildblock den vorherigen/nächsten Textblock suchen
      - Daraus je Bildblock pre-/post-Anker (je max. max_anchor_words Wörter)
    """
    doc = fitz.open(pdf_path)
    anchors_per_page: List[List[ImageAnchor]] = []

    try:
        for page in doc:
            raw = page.get_text("rawdict")
            blocks = raw.get("blocks", [])

            simple_blocks = []
            for b in blocks:
                btype = b.get("type")
                if btype == 0:  # Textblock
                    texts: List[str] = []
                    for line in b.get("lines", []):
                        for span in line.get("spans", []):
                            texts.append(span.get("text", ""))
                    text = " ".join(texts).strip()
                    if text:
                        simple_blocks.append({"type": "text", "text": text})
                elif btype == 1:  # Bildblock
                    simple_blocks.append({"type": "image"})

            page_anchors: List[ImageAnchor] = []

            for idx, block in enumerate(simple_blocks):
                if block["type"] != "image":
                    continue

                pre_text = ""
                post_text = ""

                # vorheriger Textblock
                for j in range(idx - 1, -1, -1):
                    if simple_blocks[j]["type"] == "text":
                        pre_text = simple_blocks[j]["text"]
                        break

                # nächster Textblock
                for j in range(idx + 1, len(simple_blocks)):
                    if simple_blocks[j]["type"] == "text":
                        post_text = simple_blocks[j]["text"]
                        break

                if not pre_text and not post_text:
                    continue

                def last_words(t: str) -> str:
                    words = t.split()
                    return " ".join(words[-max_anchor_words:]) if words else ""

                def first_words(t: str) -> str:
                    words = t.split()
                    return " ".join(words[:max_anchor_words]) if words else ""

                page_anchors.append(
                    ImageAnchor(
                        pre=last_words(pre_text) if pre_text else "",
                        post=first_words(post_text) if post_text else "",
                    )
                )

            anchors_per_page.append(page_anchors)

    finally:
        doc.close()

    return anchors_per_page


def _find_subsequence(haystack: List[str], needle: List[str]) -> int:
    """
    Sucht needle (Wortliste) exakt in haystack und gibt Startindex zurück
    oder -1, falls nicht gefunden.
    """
    if not needle:
        return -1
    n = len(needle)
    limit = len(haystack) - n + 1
    for i in range(limit):
        if haystack[i : i + n] == needle:
            return i
    return -1


def mark_ocr_text_with_anchors(
    ocr_text: str,
    anchors: List[ImageAnchor],
    start_marker: str = "<<<IMAGE_TEXT_START>>>",
    end_marker: str = "<<<IMAGE_TEXT_END>>>",
) -> str:
    """
    Nimmt den OCR-Text einer Seite und eine Liste von Bildankern.

    Für jeden Anker wird versucht:
      - 'pre'-Wörter im OCR-Text zu finden
      - 'post'-Wörter im OCR-Text zu finden
      - alles dazwischen wird als Bildtext markiert.

    Falls pre oder post nicht gefunden wird, wird dieser Anker ignoriert.
    Überlappende Bereiche werden zusammengeführt.
    """
    if not anchors or not ocr_text.strip():
        return ocr_text

    words = ocr_text.split()
    ranges: List[tuple[int, int]] = []

    for a in anchors:
        pre_words = a.pre.split() if a.pre else []
        post_words = a.post.split() if a.post else []
        if not pre_words or not post_words:
            continue

        pre_idx = _find_subsequence(words, pre_words)
        post_idx = _find_subsequence(words, post_words)

        if pre_idx == -1 or post_idx == -1:
            continue

        pre_end = pre_idx + len(pre_words)
        if pre_end >= post_idx:
            continue

        ranges.append((pre_end, post_idx))

    if not ranges:
        return ocr_text

    # Bereiche sortieren und zusammenführen
    ranges.sort()
    merged: List[list[int]] = []
    for start, end in ranges:
        if not merged or start > merged[-1][1]:
            merged.append([start, end])
        else:
            merged[-1][1] = max(merged[-1][1], end)

    out: List[str] = []
    cur = 0

    for start, end in merged:
        if cur < start:
            out.extend(words[cur:start])
        if start < end:
            out.append(start_marker)
            out.extend(words[start:end])
            out.append(end_marker)
        cur = end

    if cur < len(words):
        out.extend(words[cur:])

    return " ".join(out)
