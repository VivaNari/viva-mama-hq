"""
Reference ranges Viva may use when a report prints none.

The analysis prompt allows exactly two sources for a range: the one printed on
her report, or a row of this table. Never the model's general knowledge. Each
row names its published source.

Every row comes from the clinical team's "Test Readings" sheet (final review file,
2026-12-02), which answers Clinician Rule A9.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class ReferenceRow:
    analyte: str
    stage: str  # who and when, in words
    normal: str
    note: str
    source: str
    reviewed_by: Optional[str] = None
    reviewed_on: Optional[str] = None


_TEST_READINGS = "VivaMama clinical team (Test Readings sheet)"
_SHEET_DATE = "2026-12-02"

# Tracker 10.2: only the tests the clinical team approved in the "Test Readings" sheet
# (Clinician Rule A9). For any other test Viva uses the range printed on the report, or
# none. The code applies the same values (app.attachments.test_readings), so the model's
# reading and the banner agree.
REFERENCE_TABLE: List[ReferenceRow] = [
    ReferenceRow(
        "Haemoglobin (Hb)",
        "pregnancy, months 1-3 and 7-9",
        "11.0 g/dL or more",
        "below 11.0 is low; below 7.0 is very low",
        "Anemia Mukt Bharat; " + _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
    ReferenceRow(
        "Haemoglobin (Hb)",
        "pregnancy, months 4-6",
        "10.5 g/dL or more",
        "below 10.5 is low; below 7.0 is very low",
        "Anemia Mukt Bharat; " + _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
    ReferenceRow(
        "Haemoglobin (Hb)",
        "after delivery and while breastfeeding",
        "12.0 g/dL or more",
        "non-pregnant women's cut-off; below 8.0 is very low",
        _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
    ReferenceRow(
        "Haemoglobin (Hb)",
        "child 6 to 23 months",
        "10.5 g/dL or more",
        "below 7.0 is very low",
        "Anemia Mukt Bharat; " + _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
    ReferenceRow(
        "Plasma glucose 2 hours after a 75 g glucose drink (no fasting needed)",
        "pregnancy",
        "below 140 mg/dL",
        "140 or more needs a doctor; done at the first visit and again at 24-28 weeks",
        "National Guidelines for Diagnosis & Management of GDM; " + _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
    ReferenceRow(
        "TSH",
        "pregnancy",
        "months 1-3: 0.1-2.5; months 4-6: 0.2-3.0; months 7-9: 0.3-3.0 mIU/L",
        "tested only in women at high risk",
        _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
    ReferenceRow(
        "Blood pressure",
        "pregnancy and up to 6 weeks after delivery",
        "below 140/90 mmHg",
        "140/90 or more is high; lower number 110 or more needs a hospital now",
        _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
    ReferenceRow(
        "Urine albumin (protein)",
        "pregnancy",
        "nil",
        "2+ or more is significant; trace or 1+ is discussed at the next visit",
        _TEST_READINGS,
        _TEST_READINGS,
        _SHEET_DATE,
    ),
]

CLINICAL_SIGNOFF_COMPLETE = all(r.reviewed_by for r in REFERENCE_TABLE)


def render_reference_table() -> str:
    lines = []
    for r in REFERENCE_TABLE:
        lines.append(f"- {r.analyte} [{r.stage}]: normal {r.normal}; {r.note}")
    return "\n".join(lines)
