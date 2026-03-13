from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from ocr_pipeline.config import PROJECT_ROOT, INPUT_PDF_DIR, OUTPUT_JSON_DIR
from ocr_pipeline.ocr.pdf_render import iter_pdf_files
from ocr_pipeline.parsing.metadata import parse_filename_meta, ExamMeta


def build_json_skeleton(meta: ExamMeta) -> Dict[str, Any]:
    """
    Erzeugt das JSON-Skelett für einen Prüfungsbogen.

    - metainformationen_pruefungsbogen: nur das, was wir jetzt schon sicher wissen
    - schema_aufgabe: finale Struktur pro Aufgabe, aber noch leer
    - aufgaben: später gefüllt, jetzt noch []
    """
    return {
        "metainformationen_pruefungsbogen": {
            "Beruf": meta.beruf,
            "Prüfungstermin": meta.pruefungstermin,
            "Prüfungsbereich": meta.pruefungsbereich,
            "PruefungsCode": meta.raw_code,
        },
        "aufgaben": [],
    }

def main() -> None:
    print(f"Projektwurzel: {PROJECT_ROOT}")
    print(f"Suche PDFs unter: {INPUT_PDF_DIR}")
    print(f"JSON-Output unter: {OUTPUT_JSON_DIR}")

    OUTPUT_JSON_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = list(iter_pdf_files(INPUT_PDF_DIR))
    if not pdf_files:
        print("Keine PDFs gefunden.")
        return

    results: List[Dict[str, Any]] = []

    for pdf_path in pdf_files:
        rel_from_input = pdf_path.relative_to(INPUT_PDF_DIR)
        out_dir = OUTPUT_JSON_DIR / rel_from_input.parent 
        out_dir.mkdir(parents=True, exist_ok=True)

        meta = parse_filename_meta(pdf_path)
        data = build_json_skeleton(meta)

        out_path = out_dir / f"{pdf_path.stem}.json"

        out_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print(f"- {rel_from_input} -> {out_path.relative_to(PROJECT_ROOT)}")

        results.append(
            {
                "pdf_path": rel_from_input.as_posix(),
                "json_path": out_path.relative_to(PROJECT_ROOT).as_posix(),
                "beruf": meta.beruf,
                "termin": meta.pruefungstermin,
                "bereich": meta.pruefungsbereich,
                "aufgabentyp": meta.aufgabentyp,
            }
        )

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = OUTPUT_JSON_DIR / f"json_meta_{timestamp}.log"

    lines = []
    for r in results:
        lines.append(
            f"{r['pdf_path']} -> {r['json_path']} | {r['beruf']} | "
            f"{r['termin']} | {r['bereich']} | {r['aufgabentyp']}"
        )

    log_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"\nMeta-Log geschrieben nach: {log_path.relative_to(PROJECT_ROOT)}")
    print(f"Anzahl JSON-Dateien: {len(results)}")


if __name__ == "__main__":
    main()
