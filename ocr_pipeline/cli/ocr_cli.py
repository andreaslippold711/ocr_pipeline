from __future__ import annotations

import csv
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from ocr_pipeline.config import (
    PROJECT_ROOT,
    INPUT_PDF_DIR,
    OUTPUT_LOG_DIR,
    OUTPUT_TEXT_DIR,
    TMP_IMAGE_DIR,
    CLEAN_TMP_IMAGES_AFTER_RUN,
    VLLM_HOST,
    DEEPSEEK_OCR_MODEL,
)
from ocr_pipeline.ocr.pdf_render import iter_pdf_files, render_pdf_to_images
from ocr_pipeline.ocr.deepseek_client import ocr_image_via_api
from ocr_pipeline.ocr.pdf_layout import extract_image_anchors_for_pdf, mark_ocr_text_with_anchors
from ocr_pipeline.ocr.pdf_text import extract_pdf_full_text


def process_pdf(pdf_path: Path) -> Dict[str, Any]:
    """
    Verarbeitet eine PDF vollständig:
      - erzeugt pypdf-Volltext
      - rendert Seiten zu PNG
      - liest Bildpositionen und Ankertexte aus der PDF
      - OCR je Seite (DeepSeek)
      - markiert Textbereiche, die zwischen den Ankertexten liegen
      - speichert Ergebnis als Markdown
    """
    rel = pdf_path.relative_to(PROJECT_ROOT)
    stem = pdf_path.stem  # z.B. "S19FKWI"

    result: Dict[str, Any] = {
        "pdf_path": rel.as_posix(),
        "status": "",
        "output_markdown": "",
        "error": "",
        "num_pages": 0,
        "num_images": 0,
        "pypdf_text": "",
        "pypdf_error": "",
    }

    # pypdf-Text erzeugen (ein File pro PDF direkt in OUTPUT_TEXT_DIR)
    try:
        full_text = extract_pdf_full_text(pdf_path)
        pypdf_path = OUTPUT_TEXT_DIR / f"{stem}.pypdf.txt"
        OUTPUT_TEXT_DIR.mkdir(parents=True, exist_ok=True)
        pypdf_path.write_text(full_text, encoding="utf-8")
        result["pypdf_text"] = pypdf_path.relative_to(PROJECT_ROOT).as_posix()
    except Exception as exc:
        result["pypdf_error"] = repr(exc)

    try:
        # Bild-Anker pro Seite aus der PDF-Struktur
        anchors_per_page = extract_image_anchors_for_pdf(pdf_path)

        # Seitenbilder für OCR rendern
        image_paths = render_pdf_to_images(pdf_path, base_output_dir=TMP_IMAGE_DIR)
        result["num_pages"] = len(image_paths)
        result["num_images"] = sum(len(a) for a in anchors_per_page)

        page_texts: List[str] = []

        for page_index, img_path in enumerate(image_paths):
            page_no = page_index + 1
            print(f"  Seite {page_no}/{len(image_paths)} -> OCR-API ...", flush=True)

            page_md_raw = ocr_image_via_api(img_path).strip()
            anchors_for_page = (
                anchors_per_page[page_index]
                if page_index < len(anchors_per_page)
                else []
            )

            page_md_effective = mark_ocr_text_with_anchors(page_md_raw, anchors_for_page)

            page_block = (
                f"# Seite {page_no}\n\n{page_md_effective}"
                if page_md_effective
                else f"# Seite {page_no}\n\n"
            )
            page_texts.append(page_block)

        full_markdown = "\n\n".join(page_texts)

        out_path = OUTPUT_TEXT_DIR / f"{stem}.md"
        OUTPUT_TEXT_DIR.mkdir(parents=True, exist_ok=True)
        out_path.write_text(full_markdown, encoding="utf-8")

        result["status"] = "ok"
        result["output_markdown"] = out_path.relative_to(PROJECT_ROOT).as_posix()

    except Exception as exc:
        result["status"] = "error"
        result["error"] = repr(exc)

    return result


def main() -> None:
    print(f"Projektwurzel: {PROJECT_ROOT}")
    print(f"Suche PDFs unter: {INPUT_PDF_DIR}")

    OUTPUT_TEXT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_LOG_DIR.mkdir(parents=True, exist_ok=True)
    TMP_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = list(iter_pdf_files(INPUT_PDF_DIR))
    if not pdf_files:
        print("Keine PDFs gefunden.")
        return

    results: List[Dict[str, Any]] = []

    for pdf_path in pdf_files:
        rel = pdf_path.relative_to(PROJECT_ROOT)
        print(f"\nVerarbeite {rel} ...")
        res = process_pdf(pdf_path)

        status = res["status"]
        if status == "ok":
            print(f"  -> OK, Ausgabe: {res['output_markdown']}")
            if res.get("pypdf_text"):
                print(f"     pypdf:  {res['pypdf_text']}")
            if res.get("pypdf_error"):
                print(f"     pypdf-Fehler: {res['pypdf_error']}")
            print(f"     Seiten: {res.get('num_pages', 0)}")
            print(f"     Bilder: {res.get('num_images', 0)}")
        else:
            print(f"  -> FEHLER: {res['error']}")
            if res.get("pypdf_error"):
                print(f"     pypdf-Fehler: {res['pypdf_error']}")

        results.append(res)

    # CSV-Log schreiben
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = OUTPUT_LOG_DIR / f"deepseek_ocr_{timestamp}.csv"

    fieldnames = [
        "pdf_path",
        "status",
        "output_markdown",
        "error",
        "num_pages",
        "num_images",
        "pypdf_text",
        "pypdf_error",
    ]
    with log_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\nLog geschrieben nach: {log_path.relative_to(PROJECT_ROOT)}")

    # Zusammenfassung
    total_pdfs = len(results)
    ok_count = sum(1 for r in results if r.get("status") == "ok")
    error_count = sum(1 for r in results if r.get("status") == "error")
    total_pages = sum(int(r.get("num_pages", 0)) for r in results)
    total_images = sum(int(r.get("num_images", 0)) for r in results)
    pypdf_ok = sum(1 for r in results if r.get("pypdf_text"))

    print("\n=== Zusammenfassung ===")
    print(f"PDFs gesamt:             {total_pdfs}")
    print(f"  davon OK (OCR):        {ok_count}")
    print(f"  davon Fehler (OCR):    {error_count}")
    print(f"Gerenderte Seiten:       {total_pages}")
    print(f"In PDF erkannte Bilder:  {total_images}")
    print(f"PDFs mit pypdf-Text:     {pypdf_ok}")

    print("\nAktive Konfiguration:")
    print(f"- VLLM_HOST:                       {VLLM_HOST}")
    print(f"- Modell:                          {DEEPSEEK_OCR_MODEL}")
    print(f"- Temp-Images automatisch löschen: {CLEAN_TMP_IMAGES_AFTER_RUN}")

    # Temp-Bilder aufräumen
    if CLEAN_TMP_IMAGES_AFTER_RUN:
        shutil.rmtree(TMP_IMAGE_DIR, ignore_errors=True)
        print(f"\nTemp-Bilder gelöscht: {TMP_IMAGE_DIR.relative_to(PROJECT_ROOT)}")


if __name__ == "__main__":
    main()
