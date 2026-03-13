# ocr_pipeline/diff_marking.py

from __future__ import annotations

import difflib
from typing import List


def _max_consecutive_overlap(b_words: List[str], seg_words: List[str]) -> float:
    """
    Liefert den maximalen Anteil übereinstimmender Wörter, wenn man das Segment
    über den Baseline-Text schiebt.

    1.0 = Segment kommt genau so (als zusammenhängende Wortsequenz) im Baseline-Text vor.
    0.0 = kein Wort des Segments passt irgendwo hintereinander.
    """
    L = len(seg_words)
    if L == 0 or not b_words:
        return 0.0

    max_score = 0.0
    # Sliding Window über den Baseline-Text
    for i in range(0, len(b_words) - L + 1):
        window = b_words[i : i + L]
        matches = sum(1 for w1, w2 in zip(window, seg_words) if w1 == w2)
        score = matches / L
        if score > max_score:
            max_score = score
            if max_score >= 1.0:
                break

    return max_score


def mark_ocr_only(
    ocr_text: str,
    baseline_text: str,
    start_marker: str = "<<<IMAGE_TEXT_START>>>",
    end_marker: str = "<<<IMAGE_TEXT_END>>>",
    min_words_for_marking: int = 4,
    max_baseline_overlap: float = 0.5,
) -> str:
    """
    Markiert nur größere OCR-Segmente, die im Baseline-Text so nicht vorkommen.

    Logik:
      - SequenceMatcher auf Wortebene
      - 'equal' -> unverändert übernehmen
      - 'insert' / 'replace' -> Kandidaten-Segmente
        * wenn Segment zu kurz (< min_words_for_marking) -> NICHT markieren
        * sonst: maximalen Überlappungsgrad mit Baseline berechnen
          - wenn overlap >= max_baseline_overlap -> als normaler Text übernehmen
          - sonst -> mit Markern einklammern
      - 'delete' (nur in Baseline) -> ignorieren
    """
    o_words = ocr_text.split()
    b_words = baseline_text.split()

    sm = difflib.SequenceMatcher(a=b_words, b=o_words)
    out: List[str] = []

    for tag, ia0, ia1, ib0, ib1 in sm.get_opcodes():
        if tag == "equal":
            out.extend(o_words[ib0:ib1])

        elif tag in ("insert", "replace"):
            seg_words = o_words[ib0:ib1]
            if not seg_words:
                continue

            # sehr kurze Segmente nie markieren (z. B. einzelne Wörter wie "richtigen")
            if len(seg_words) < min_words_for_marking:
                out.extend(seg_words)
                continue

            overlap = _max_consecutive_overlap(b_words, seg_words)

            if overlap >= max_baseline_overlap:
                # Segment sieht stark nach normalem PDF-Text aus
                out.extend(seg_words)
            else:
                # Segment unterscheidet sich stark -> als Bildtext-Kandidat markieren
                out.append(start_marker)
                out.extend(seg_words)
                out.append(end_marker)

        elif tag == "delete":
            # Text nur in Baseline ignorieren
            continue

    return " ".join(out)
