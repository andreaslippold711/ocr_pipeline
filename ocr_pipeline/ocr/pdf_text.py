from __future__ import annotations

from pathlib import Path
from typing import List

from pypdf import PdfReader


def extract_pdf_text_by_page(pdf_path: Path) -> List[str]:
    """
    Extrahiert den eingebetteten Text aus der PDF, Seite für Seite.
    (Kein OCR, nur 'echter' PDF-Text.)
    """
    reader = PdfReader(str(pdf_path))
    texts: List[str] = []

    for page in reader.pages:
        page_text = page.extract_text() or ""
        texts.append(page_text)

    return texts


def extract_pdf_full_text(pdf_path: Path, separator: str = "\n\n") -> str:
    """
    Volltext der PDF (einfach alle Seiten zusammengehängt).
    """
    return separator.join(extract_pdf_text_by_page(pdf_path))
