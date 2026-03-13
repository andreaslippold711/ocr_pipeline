# ocr_pipeline/metadata.py

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ExamMeta:
    beruf: str
    pruefungstermin: str
    pruefungsbereich: str
    aufgabentyp: str
    raw_code: str


SEASON_MAP = {
    "S": "Sommer",
    "W": "Winter",
}

BERUF_CODES = {
    "FK": "Fachübergreifend",              
    "KE": "Kaufmann/-frau im Einzelhandel"
}

BEREICH_CODES = {
    "WI": "Wirtschafts- und Sozialkunde",
    "GP": "Geschäftsprozesse",
}


def parse_filename_meta(pdf_path: Path) -> ExamMeta:
    """
    Erwartet Codes wie S19FKWI, W20KEGP etc.
    """
    stem = pdf_path.stem.upper().replace(" ", "")
    raw = stem

    if len(stem) < 7:
        return ExamMeta(
            beruf=stem,
            pruefungstermin="unbekannt",
            pruefungsbereich="unbekannt",
            aufgabentyp="unbekannt",
            raw_code=raw,
        )

    saison_code = stem[0]
    jahr_kurz = stem[1:3]
    beruf_code = stem[3:5]
    bereich_code = stem[5:7]

    saison = SEASON_MAP.get(saison_code, saison_code)
    pruefungstermin = f"{saison} 20{jahr_kurz}"

    beruf = BERUF_CODES.get(beruf_code, beruf_code)
    pruefungsbereich = BEREICH_CODES.get(bereich_code, bereich_code)

    if bereich_code == "WI":
        aufgabentyp = "ungebundene Aufgabe"
    else:
        aufgabentyp = "unbekannt"

    return ExamMeta(
        beruf=beruf,
        pruefungstermin=pruefungstermin,
        pruefungsbereich=pruefungsbereich,
        aufgabentyp=aufgabentyp,
        raw_code=raw,
    )
