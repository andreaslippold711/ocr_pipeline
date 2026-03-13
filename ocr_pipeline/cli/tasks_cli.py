# ocr_pipeline/tasks_cli.py

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from ocr_pipeline.config import PROJECT_ROOT, INPUT_PDF_DIR, OUTPUT_JSON_DIR, OUTPUT_TEXT_DIR
from ocr_pipeline.ocr.pdf_render import iter_pdf_files
from ocr_pipeline.parsing.metadata import parse_filename_meta
from ocr_pipeline.parsing.task_parser import parse_tasks_from_ocr


def main() -> None:
    print(f"Projektwurzel: {PROJECT_ROOT}")
    print(f"Suche PDFs unter: {INPUT_PDF_DIR}")
    print(f"OCR-Text unter: {OUTPUT_TEXT_DIR}")
    print(f"JSON-Skelette unter: {OUTPUT_JSON_DIR}")

    pdf_files = list(iter_pdf_files(INPUT_PDF_DIR))
    if not pdf_files:
        print("Keine PDFs gefunden.")
        return

    results: List[Dict[str, Any]] = []

    for pdf_path in pdf_files:
        rel_from_input = pdf_path.relative_to(INPUT_PDF_DIR)  # z.B. 219/S19FKWI.pdf
        exam_code = pdf_path.stem                        # z.B. S19FKWI

        ocr_path = OUTPUT_TEXT_DIR / f"{exam_code}.md"
        json_dir = OUTPUT_JSON_DIR / rel_from_input.parent  # z.B. output/json/219
        json_path = json_dir / f"{exam_code}.json"

        print(f"\nVerarbeite {rel_from_input} ...")

        if not ocr_path.exists():
            print(f"  -> OCR-Datei fehlt: {ocr_path.relative_to(PROJECT_ROOT)} (übersprungen)")
            continue

        if not json_path.exists():
            print(f"  -> JSON-Skelett fehlt: {json_path.relative_to(PROJECT_ROOT)} (übersprungen)")
            continue

        # OCR-Text laden
        md_text = ocr_path.read_text(encoding="utf-8")

        # Aufgaben parsen
        tasks = parse_tasks_from_ocr(md_text)
        print(f"  -> Gefundene Aufgaben: {len(tasks)}")

        # Metadaten (zur Befüllung der Aufgabenslots)
        meta = parse_filename_meta(pdf_path)

        # JSON laden
        data = json_path.read_text(encoding="utf-8")
        obj = json.loads(data)

        aufgaben_json: List[Dict[str, Any]] = []

        for t in tasks:
            aufgaben_json.append(
                {
                    "metainformationen": {
                        "Beruf": meta.beruf,
                        "Prüfungstermin": meta.pruefungstermin,
                        "Prüfungsbereich": meta.pruefungsbereich,
                        "Aufgabennummer des Prüfungsbogens": t.nr,
                        "Aufgabentyp": meta.aufgabentyp,
                        "Aufgabenart": "",  # vorerst leer
                    },
                    "Aufgabe": {
                        "Situationstext": t.situation,
                        "Abbildungstext": t.abbildungstext,
                        "Aufgabentext": t.aufgabentext,
                        "Antwortalternativen": t.antwortalternativen,
                    },
                }
            )


        obj["aufgaben"] = aufgaben_json

        # JSON zurückschreiben
        json_dir.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(obj, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print(f"  -> JSON aktualisiert: {json_path.relative_to(PROJECT_ROOT)}")

        results.append(
            {
                "pdf_path": rel_from_input.as_posix(),
                "json_path": json_path.relative_to(PROJECT_ROOT).as_posix(),
                "num_tasks": len(tasks),
            }
        )

    # kleines Log
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = OUTPUT_JSON_DIR / f"tasks_fill_{timestamp}.log"

    lines = []
    for r in results:
        lines.append(
            f"{r['pdf_path']} -> {r['json_path']} | Aufgaben: {r['num_tasks']}"
        )

    OUTPUT_JSON_DIR.mkdir(parents=True, exist_ok=True)
    log_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"\nLog geschrieben nach: {log_path.relative_to(PROJECT_ROOT)}")
    print(f"Anzahl verarbeiteter Prüfungsbögen: {len(results)}")
    

if __name__ == "__main__":
    main()
