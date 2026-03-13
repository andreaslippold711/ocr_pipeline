# ocr_pipeline/parsing/task_parser.py

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict
import re


@dataclass
class ParsedTask:
    nr: int
    situation: str
    abbildungstext: str
    aufgabentext: str
    antwortalternativen: List[str]


def _clean_ocr_text(text: str) -> str:
    """OCR-Markdown bereinigen: Zeilenenden, ** entfernen, # Seite X Zeilen löschen."""
    t = text.replace("\r\n", "\n").replace("\r", "\n")
    t = t.replace("\ufeff", "")
    # Markdown-Bold weg
    t = t.replace("**", "")
    # Seitenüberschriften entfernen
    t = re.sub(r"^# Seite \d+\s*$", "", t, flags=re.MULTILINE)
    return t


# ---------------------------------------------------------------------------

def _extract_situationen(lines: List[str]) -> Dict[int, str]:
    """'Situation zur X. (bis Y.) Aufgabe' auf Aufgaben-Nummern mappen."""
    situations: Dict[int, str] = {}

    rx_multi = re.compile(
        r"^\s*Situation zur (\d+)\.\s*(?:bis|und)\s*(\d+)\.\s*Aufgabe[n]?\s*$"
    )
    rx_single = re.compile(
        r"^\s*Situation zur (\d+)\.\s*Aufgabe[n]?\s*$"
    )

    rx_task = re.compile(r"^\s*\d+\.\s*Aufgabe")
    rx_abb = re.compile(r"^\s*Abbildung zur (\d+)\. (bis \d+\. )?Aufgabe")

    def is_boundary(s: str) -> bool:
        s = s.strip()
        if not s:
            return False
        return (
            rx_multi.match(s)
            or rx_single.match(s)
            or rx_abb.match(s)
            or rx_task.match(s)
        )

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        m_multi = rx_multi.match(line)
        m_single = rx_single.match(line)

        if not (m_multi or m_single):
            i += 1
            continue

        if m_multi:
            start = int(m_multi.group(1))
            end = int(m_multi.group(2))
        else:
            start = end = int(m_single.group(1))

        i += 1
        block: List[str] = []
        while i < n:
            l = lines[i]
            if is_boundary(l):
                break
            block.append(l)
            i += 1

        text = "\n".join(block).strip()
        if text:
            for nr in range(start, end + 1):
                if nr in situations and situations[nr]:
                    situations[nr] = situations[nr] + "\n\n" + text
                else:
                    situations[nr] = text

    return situations


# ---------------------------------------------------------------------------

def _extract_abbildungen(lines: List[str]) -> Dict[int, str]:
    """'Abbildung zur X. (bis Y.) Aufgabe' auf Aufgaben-Nummern mappen."""
    abbildungen: Dict[int, str] = {}

    rx_multi = re.compile(
        r"^\s*Abbildung zur (\d+)\.\s*(?:bis|und)\s*(\d+)\.\s*Aufgabe[n]?\s*$"
    )
    rx_single = re.compile(
        r"^\s*Abbildung zur (\d+)\.\s*Aufgabe[n]?\s*$"
    )

    rx_sit_multi = re.compile(
        r"^\s*Situation zur (\d+)\.\s*(?:bis|und)\s*(\d+)\.\s*Aufgabe[n]?\s*$"
    )
    rx_sit_single = re.compile(
        r"^\s*Situation zur (\d+)\.\s*Aufgabe[n]?\s*$"
    )
    rx_task = re.compile(r"^\s*\d+\.\s*Aufgabe")

    def is_boundary(s: str) -> bool:
        s = s.strip()
        if not s:
            return False
        return (
            rx_multi.match(s)
            or rx_single.match(s)
            or rx_sit_multi.match(s)
            or rx_sit_single.match(s)
            or rx_task.match(s)
        )

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        m_multi = rx_multi.match(line)
        m_single = rx_single.match(line)

        if not (m_multi or m_single):
            i += 1
            continue

        if m_multi:
            start = int(m_multi.group(1))
            end = int(m_multi.group(2))
        else:
            start = end = int(m_single.group(1))

        i += 1
        block: List[str] = []
        while i < n:
            l = lines[i]
            if is_boundary(l):
                break
            block.append(l)
            i += 1

        text = "\n".join(block).strip()
        if text:
            for nr in range(start, end + 1):
                if nr in abbildungen and abbildungen[nr]:
                    abbildungen[nr] = abbildungen[nr] + "\n\n" + text
                else:
                    abbildungen[nr] = text

    return abbildungen


# ---------------------------------------------------------------------------

def _split_task_body(body: str) -> tuple[str, List[str]]:
    """
    Block hinter 'N. Aufgabe' in Aufgabentext + Antworten aufteilen.
    Schneidet ggf. einen nachfolgenden 'Abbildung zur ... Aufgabe'-Block ab.
    """
    lines = body.splitlines()

    # Abbildungsblock komplett entfernen (Header + alles danach im Body)
    rx_abb_head = re.compile(
        r"^\s*Abbildung zur \d+\.\s*(?:bis|und)\s*\d+\.\s*Aufgabe[n]?"
    )
    rx_sit_multi_head = re.compile(
        r"^\s*Situation zur \d+\.\s*(?:bis|und)\s*\d+\.\s*Aufgabe[n]?"
    )
    rx_sit_single_head = re.compile(
        r"^\s*Situation zur \d+\.\s*Aufgabe[n]?"
    )

    cut_idx = None
    for idx, line in enumerate(lines):
        if (
            rx_abb_head.match(line)
            or rx_sit_multi_head.match(line)
            or rx_sit_single_head.match(line)
        ):
            cut_idx = idx
            break

    if cut_idx is not None:
        lines = lines[:cut_idx]

    answer_pattern = re.compile(r"^\s*\d+\.\s+")

    first_answer_idx = None
    for idx, line in enumerate(lines):
        if answer_pattern.match(line):
            first_answer_idx = idx
            break

    if first_answer_idx is None:
        # Keine Antwortzeilen -> Offen-Antwort-Aufgabe
        return "\n".join(lines).strip(), []

    aufgabentext = "\n".join(lines[:first_answer_idx]).strip()

    answers: List[str] = []
    current: List[str] = []

    for line in lines[first_answer_idx:]:
        if answer_pattern.match(line):
            if current:
                answers.append("\n".join(current).strip())
                current = []
            current.append(line.strip())
        else:
            current.append(line)

    if current:
        answers.append("\n".join(current).strip())

    return aufgabentext, answers


# ---------------------------------------------------------------------------

def parse_tasks_from_ocr(text: str) -> List[ParsedTask]:
    """
    Parst OCR-Text in ParsedTask-Objekte:
    - Situation zur N. Aufgabe
    - Abbildung zur N. Aufgabe
    - N. Aufgabe + Antworten
    """
    cleaned = _clean_ocr_text(text)
    lines = cleaned.splitlines()

    situation_by_nr = _extract_situationen(lines)
    abbildung_by_nr = _extract_abbildungen(lines)

    tasks: List[ParsedTask] = []

    # WICHTIG: ^ am Zeilenanfang, damit '... bis 8. Aufgabe' NICHT als Header erkannt wird
    task_pattern = re.compile(
        r"^\s*(\d+)\.\s*Aufgabe\s*(.*?)(?=^\s*\d+\.\s*Aufgabe|\Z)",
        re.MULTILINE | re.DOTALL,
    )

    for match in task_pattern.finditer(cleaned):
        nr_str, body = match.groups()
        nr = int(nr_str)
        body = body.strip()
        if not body:
            continue

        aufgabentext, antwortalternativen = _split_task_body(body)

        situation = situation_by_nr.get(nr, "").strip()
        abbildung = abbildung_by_nr.get(nr, "").strip()

        tasks.append(
            ParsedTask(
                nr=nr,
                situation=situation,
                abbildungstext=abbildung,
                aufgabentext=aufgabentext,
                antwortalternativen=antwortalternativen,
            )
        )

    return tasks
