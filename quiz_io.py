"""
quiz_io.py
CSV import (and template export) for bulk-loading quiz questions, so users
don't have to add questions one by one through the UI.

Expected CSV columns (header row required, case-insensitive):
    question, option_a, option_b, option_c, option_d, answer, fun_fact (optional)

`answer` may be a letter (A/B/C/D), a 1-based number (1-4), or the exact
text of the correct option.
"""

import csv
import io
from typing import Dict, List

REQUIRED_COLUMNS = ["question", "option_a", "option_b", "option_c", "option_d", "answer"]


def _resolve_answer_index(answer_raw: str, options: List[str]) -> int:
    key = (answer_raw or "").strip().lower().rstrip(".")
    letter_map = {"a": 0, "b": 1, "c": 2, "d": 3}
    if key in letter_map:
        return letter_map[key]
    if key.isdigit():
        n = int(key)
        if 1 <= n <= len(options):
            return n - 1
        if 0 <= n < len(options):
            return n
    for idx, opt in enumerate(options):
        if opt.strip().lower() == (answer_raw or "").strip().lower():
            return idx
    return 0  # fallback — caller surfaces a warning for rows that needed this


def parse_quiz_csv(file_bytes) -> List[Dict]:
    """
    Parse uploaded CSV bytes into a list of question dicts:
    [{"question": str, "options": [str,str,str,str], "answer_index": int, "fun_fact": str}, ...]
    Raises ValueError with a human-readable message on missing columns or empty data.
    """
    if isinstance(file_bytes, bytes):
        text = file_bytes.decode("utf-8-sig", errors="replace")
    else:
        text = file_bytes

    reader = csv.DictReader(io.StringIO(text))
    fieldnames = [h.strip().lower() for h in (reader.fieldnames or [])]
    missing = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
    if missing:
        raise ValueError(
            "CSV is missing required column(s): " + ", ".join(missing) +
            ". Required columns: " + ", ".join(REQUIRED_COLUMNS) + " (fun_fact is optional)."
        )

    questions = []
    skipped = 0
    ambiguous_answers = 0
    for row in reader:
        row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        options = [row.get("option_a", ""), row.get("option_b", ""), row.get("option_c", ""), row.get("option_d", "")]
        question_text = row.get("question", "")
        if not question_text or not all(options):
            skipped += 1
            continue
        answer_raw = row.get("answer", "")
        answer_index = _resolve_answer_index(answer_raw, options)
        key = answer_raw.strip().lower().rstrip(".")
        if key not in ("a", "b", "c", "d") and not key.isdigit() and \
           answer_raw.strip().lower() not in [o.lower() for o in options]:
            ambiguous_answers += 1
        questions.append({
            "question": question_text,
            "options": options,
            "answer_index": answer_index,
            "fun_fact": row.get("fun_fact", ""),
        })

    if not questions:
        raise ValueError("No valid question rows found — check that every row has a question and all 4 options filled in.")

    questions_meta = {"skipped_rows": skipped, "ambiguous_answers": ambiguous_answers}
    return questions, questions_meta


def sample_csv_template() -> str:
    """A ready-to-download CSV template matching the expected column format."""
    rows = [
        ["question", "option_a", "option_b", "option_c", "option_d", "answer", "fun_fact"],
        ["Which planet is known as the Red Planet?", "Venus", "Mars", "Jupiter", "Saturn", "B",
         "Mars gets its color from iron oxide, or rust, covering its surface."],
        ["What is the largest planet in our solar system?", "Earth", "Saturn", "Jupiter", "Neptune", "C",
         "Jupiter is so large that over 1,300 Earths could fit inside it."],
        ["How many moons does Earth have?", "0", "1", "2", "4", "B",
         "Earth's Moon is the fifth largest moon in the entire solar system."],
    ]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerows(rows)
    return buf.getvalue()
