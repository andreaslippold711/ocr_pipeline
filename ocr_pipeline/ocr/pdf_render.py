# ocr_pipeline/pdf_render.py

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

import fitz

from ocr_pipeline.config import PROJECT_ROOT, INPUT_PDF_DIR, TMP_IMAGE_DIR


def iter_pdf_files(root: Path = INPUT_PDF_DIR) -> Iterable[Path]:
    """
    Liefert alle .pdf-Dateien unterhalb von root (rekursiv), sortiert.
    """
    return sorted(root.rglob("*.pdf"))


def render_pdf_to_images(
    pdf_path: Path,
    base_output_dir: Path = TMP_IMAGE_DIR,
    dpi: int = 200,
) -> List[Path]:
    """
    Rendert alle Seiten einer PDF als PNG-Bilder.

    Rückgabe:
        Liste der Bildpfade in Seitenreihenfolge.
    """
    rel = pdf_path.relative_to(PROJECT_ROOT)
    out_dir = base_output_dir / rel.with_suffix("")  # z.B. tmp_images/219/S19FKWI
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    image_paths: List[Path] = []

    try:
        for page_index in range(doc.page_count):
            page = doc.load_page(page_index)
            # einfache DPI-Skalierung
            mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)
            pix = page.get_pixmap(matrix=mat)
            img_path = out_dir / f"page_{page_index + 1:04d}.png"
            pix.save(str(img_path))
            image_paths.append(img_path)
    finally:
        doc.close()

    return image_paths
