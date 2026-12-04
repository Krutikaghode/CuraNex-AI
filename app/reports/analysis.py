"""Read key lab values out of a report's extracted text and flag them.

Values are found with regular expressions and judged against CuraNex's own adult
screening cut-offs (ADA for glucose and HbA1c, NCEP ATP III for lipids, KDIGO for kidney
markers, ACC/AHA for blood pressure, WHO for BMI), not against whatever the report
prints, so a report with missing or odd flags is still read the same way.

Each value gets one of three statuses:
    normal      within the healthy range
    borderline  slightly outside it, or a "pre-" range (prediabetes, overweight, ...)
    abnormal    clearly outside it

This is an educational aid, not a diagnosis.
"""

import re
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

NORMAL, BORDERLINE, ABNORMAL, UNKNOWN = "normal", "borderline", "abnormal", "unknown"
_SEVERITY = {NORMAL: 0, BORDERLINE: 1, ABNORMAL: 2}

GROUP_GLYCAEMIC = "Blood sugar and insulin"
GROUP_LIPIDS = "Cholesterol and fats"
GROUP_KIDNEY = "Kidney"
GROUP_BODY = "Body and blood pressure"

# Text between a test's name and its value: an optional "(75 g)" style note, then
# separators. Kept short so a name is never paired with a number further down the page.
_GAP = r"(?:\s*\([^)\n]{0,20}\))?[\s:=\-]{0,6}"
_NUMBER = r"(\d{1,4}(?:\.\d{1,2})?)"

Verdict = tuple[str, str]  # (status, short note)


@dataclass
class Finding:
    key: str
    label: str
    group: str
    value: float | None
    display_value: str
    unit: str
    reference: str
    status: str
    note: str


@dataclass
class Analysis:
    status: str
    headline: str
    glycaemic_status: str | None
    summary: str
    positives: list[str] = field(default_factory=list)
    concerns: list[str] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    lab_impression: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Test:
    key: str
    label: str
    group: str
    pattern: str
    unit: str
    reference: str
    judge: Callable[[float], Verdict]
    plausible: tuple[float, float]
    # Multiplier applied when the value is followed by "mmol/L" (glucose and lipids).
    mmol_factor: float | None = None


def _bands(*bands: tuple[float, str, str], last: Verdict) -> Callable[[float], Verdict]:
    """Bands are (upper bound, exclusive; status; note), in increasing order."""

    def judge(value: float) -> Verdict:
        for upper, status, note in bands:
            if value < upper:
                return status, note
        return last

    return judge


TESTS: list[Test] = [
    Test(
        "fasting_glucose",
        "Fasting glucose",
        GROUP_GLYCAEMIC,
        r"Fasting\s+(?:Plasma\s+|Blood\s+|Serum\s+)?(?:Glucose|Sugar)|Glucose,?\s+Fasting|\bFBS\b|\bFPG\b",
        "mg/dL",
        "70 - 99",
        _bands(
            (70, BORDERLINE, "low"),
            (100, NORMAL, "normal"),
            (126, BORDERLINE, "prediabetes range"),
            last=(ABNORMAL, "diabetes range"),
        ),
        (20, 1000),
        mmol_factor=18.0,
    ),
    Test(
        "ogtt_2h",
        "2 h glucose (OGTT)",
        GROUP_GLYCAEMIC,
        r"2\s*-?\s*h(?:ours?|r)?\.?\s*(?:OGTT|post[\s-]?(?:load|prandial))|\bOGTT\b|"
        r"Post[\s-]?prandial\s+(?:Blood\s+)?(?:Glucose|Sugar)|\bPPBS\b",
        "mg/dL",
        "< 140",
        _bands(
            (140, NORMAL, "normal"),
            (200, BORDERLINE, "impaired glucose tolerance"),
            last=(ABNORMAL, "diabetes range"),
        ),
        (20, 1000),
        mmol_factor=18.0,
    ),
    Test(
        "hba1c",
        "HbA1c",
        GROUP_GLYCAEMIC,
        r"\bHb\s?A1c\b|(?<!Hb)\bA1c\b|Glyc(?:at|osylat)ed\s+Ha?emoglobin",
        "%",
        "< 5.7",
        _bands(
            (5.7, NORMAL, "normal"),
            (6.5, BORDERLINE, "prediabetes range"),
            last=(ABNORMAL, "diabetes range"),
        ),
        (3, 20),
    ),
    Test(
        "random_glucose",
        "Random glucose",
        GROUP_GLYCAEMIC,
        r"Random\s+(?:Plasma\s+|Blood\s+)?(?:Glucose|Sugar)|\bRBS\b",
        "mg/dL",
        "< 140",
        _bands(
            (140, NORMAL, "normal"),
            (200, BORDERLINE, "raised"),
            last=(ABNORMAL, "diabetes range"),
        ),
        (20, 1000),
        mmol_factor=18.0,
    ),
    Test(
        "fasting_insulin",
        "Fasting insulin",
        GROUP_GLYCAEMIC,
        r"Fasting\s+(?:Serum\s+)?Insulin",
        "mu U/mL",
        "2.6 - 24.9",
        _bands((2.6, BORDERLINE, "low"), (25, NORMAL, "normal"), last=(ABNORMAL, "high")),
        (0.1, 500),
    ),
    Test(
        "insulin_2h",
        "Insulin 2 h",
        GROUP_GLYCAEMIC,
        r"Insulin,?\s*2\s*-?\s*h(?:ours?|r)?\.?",
        "mu U/mL",
        "16 - 166",
        _bands((16, BORDERLINE, "low"), (167, NORMAL, "normal"), last=(ABNORMAL, "high")),
        (0.1, 1500),
    ),
    Test(
        "total_cholesterol",
        "Total cholesterol",
        GROUP_LIPIDS,
        r"Total\s+Cholesterol|Cholesterol,?\s+Total|Serum\s+Cholesterol",
        "mg/dL",
        "< 200",
        _bands(
            (200, NORMAL, "desirable"),
            (240, BORDERLINE, "borderline high"),
            last=(ABNORMAL, "high"),
        ),
        (50, 800),
        mmol_factor=38.67,
    ),
    Test(
        "ldl",
        "LDL cholesterol",
        GROUP_LIPIDS,
        r"\bLDL(?:[\s-]*C(?:holesterol)?\b)?",
        "mg/dL",
        "< 100",
        _bands(
            (100, NORMAL, "optimal"),
            (160, BORDERLINE, "above optimal"),
            last=(ABNORMAL, "high"),
        ),
        (10, 500),
        mmol_factor=38.67,
    ),
    Test(
        "hdl",
        "HDL cholesterol",
        GROUP_LIPIDS,
        r"\bHDL(?:[\s-]*C(?:holesterol)?\b)?",
        "mg/dL",
        "> 40",
        _bands((40, ABNORMAL, "low"), last=(NORMAL, "normal")),
        (5, 200),
        mmol_factor=38.67,
    ),
    Test(
        "triglycerides",
        "Triglycerides",
        GROUP_LIPIDS,
        r"Triglycerides?|\bTG\b",
        "mg/dL",
        "< 150",
        _bands(
            (150, NORMAL, "normal"),
            (200, BORDERLINE, "borderline high"),
            last=(ABNORMAL, "high"),
        ),
        (10, 5000),
        mmol_factor=88.57,
    ),
    Test(
        "vldl",
        "VLDL cholesterol",
        GROUP_LIPIDS,
        r"\bVLDL(?:[\s-]*C(?:holesterol)?\b)?",
        "mg/dL",
        "< 30",
        _bands((30, NORMAL, "normal"), (40, BORDERLINE, "slightly high"), last=(ABNORMAL, "high")),
        (1, 300),
    ),
    Test(
        "creatinine",
        "Creatinine",
        GROUP_KIDNEY,
        r"(?<![/\w])(?:Serum\s+)?Creatinine(?!\s*Ratio)",
        "mg/dL",
        "0.7 - 1.3",
        _bands((0.7, BORDERLINE, "low"), (1.31, NORMAL, "normal"), last=(ABNORMAL, "high")),
        (0.1, 20),
    ),
    Test(
        "egfr",
        "eGFR",
        GROUP_KIDNEY,
        r"\beGFR\b|Estimated\s+GFR",
        "mL/min/1.73m2",
        "> 90",
        _bands(
            (60, ABNORMAL, "reduced kidney function"),
            (90, BORDERLINE, "mildly reduced"),
            last=(NORMAL, "normal"),
        ),
        (1, 200),
    ),
    Test(
        "uacr",
        "Urine albumin/creatinine ratio",
        GROUP_KIDNEY,
        r"(?:Urine\s+)?Albumin\s*/\s*Creatinine\s+Ratio|\bU?ACR\b|Micro\s?albumin",
        "mg/g",
        "< 30",
        _bands((30, NORMAL, "normal"), last=(ABNORMAL, "protein leaking into urine")),
        (0, 5000),
    ),
    Test(
        "bmi",
        "BMI",
        GROUP_BODY,
        r"\bBMI\b|Body\s+Mass\s+Index",
        "kg/m2",
        "18.5 - 24.9",
        _bands(
            (18.5, BORDERLINE, "underweight"),
            (25, NORMAL, "healthy weight"),
            (30, BORDERLINE, "overweight"),
            last=(ABNORMAL, "obesity range"),
        ),
        (10, 90),
    ),
]

_BP = re.compile(
    r"(?:Blood\s+Pressure|\bBP\b)[\s:=\-]{0,6}(\d{2,3})\s*/\s*(\d{2,3})", re.IGNORECASE
)
# OCR of two-column layouts can put the reading on a different line from its label, so a
# bare "132/82 mm Hg" also counts.
_BP_UNIT = re.compile(r"\b(\d{2,3})\s*/\s*(\d{2,3})\s*mm\s*Hg", re.IGNORECASE)
_URINE_GLUCOSE = re.compile(
    r"Urine\s+(?:Glucose|Sugar)[\s:=\-]{0,6}"
    r"(Negative|Nil|Absent|Not\s+detected|Trace|Positive|Present|(?:Glucose\s*)?\d\s*\+|\++)",
    re.IGNORECASE,
)
_IMPRESSION = re.compile(
    r"\b(?:Impression|Interpretation|Conclusion|Remarks?)\s*:?\s*\n?(.+?)"
    r"(?=\n\s*\n|\n\s*Reference ranges|\n\s*---|\Z)",
    re.IGNORECASE | re.DOTALL,
)


def _format(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".") if value % 1 else str(int(value))


def _find_value(test: Test, text: str) -> tuple[float, str] | None:
    pattern = re.compile(f"(?:{test.pattern}){_GAP}{_NUMBER}", re.IGNORECASE)
    for match in pattern.finditer(text):
        raw = match.group(1)
        value = float(raw)
        tail = text[match.end() : match.end() + 20].lower()
        if test.mmol_factor and "mmol" in tail:
            value = float(round(value * test.mmol_factor))
            raw = _format(value)
        if test.key == "hba1c" and "mmol/mol" in tail:  # IFCC units
            value = round(value / 10.929 + 2.15, 1)
            raw = _format(value)
        if test.plausible[0] <= value <= test.plausible[1]:
            return value, raw
    return None


def _blood_pressure(text: str) -> Finding | None:
    match = _BP.search(text) or _BP_UNIT.search(text)
    if not match:
        return None
    systolic, diastolic = int(match.group(1)), int(match.group(2))
    if not (70 <= systolic <= 260 and 40 <= diastolic <= 160 and systolic > diastolic):
        return None
    if systolic >= 140 or diastolic >= 90:
        status, note = ABNORMAL, "high, stage 2 range"
    elif systolic >= 130 or diastolic >= 80:
        status, note = BORDERLINE, "raised, stage 1 range"
    elif systolic >= 120:
        status, note = BORDERLINE, "elevated"
    elif systolic < 90 or diastolic < 60:
        status, note = BORDERLINE, "low"
    else:
        status, note = NORMAL, "normal"
    return Finding(
        "blood_pressure",
        "Blood pressure",
        GROUP_BODY,
        float(systolic),
        f"{systolic}/{diastolic}",
        "mm Hg",
        "< 120/80",
        status,
        note,
    )


def _urine_glucose(text: str) -> Finding | None:
    match = _URINE_GLUCOSE.search(text)
    if not match:
        return None
    raw = " ".join(match.group(1).split())
    negative = raw.lower() in {"negative", "nil", "absent", "not detected"}
    status, note = (NORMAL, "none detected") if negative else (ABNORMAL, "sugar in urine")
    return Finding(
        "urine_glucose",
        "Urine glucose",
        GROUP_KIDNEY,
        None,
        raw.title(),
        "",
        "Negative",
        status,
        note,
    )


def extract_findings(text: str) -> list[Finding]:
    findings: list[Finding] = []
    for test in TESTS:
        found = _find_value(test, text)
        if found is None:
            continue
        value, raw = found
        status, note = test.judge(value)
        findings.append(
            Finding(
                test.key,
                test.label,
                test.group,
                value,
                raw,
                test.unit,
                test.reference,
                status,
                note,
            )
        )
    for extra in (_urine_glucose(text), _blood_pressure(text)):
        if extra is not None:
            findings.append(extra)
    return findings


def lab_impression(text: str) -> str | None:
    match = _IMPRESSION.search(text)
    if not match:
        return None
    impression = " ".join(match.group(1).split())
    return impression[:600] or None


_SUGAR_KEYS = frozenset({"fasting_glucose", "ogtt_2h", "hba1c", "random_glucose"})


def _glycaemic_status(findings: list[Finding]) -> str | None:
    sugar = [f for f in findings if f.key in _SUGAR_KEYS]
    if not sugar:
        return None
    if any(f.status == ABNORMAL for f in sugar):
        return "Blood sugar markers are in the diabetes range"
    if any(
        f.status == BORDERLINE and ("prediabetes" in f.note or "tolerance" in f.note) for f in sugar
    ):
        return "Blood sugar markers are in the prediabetes range"
    if any(f.status == BORDERLINE for f in sugar):
        return "Some blood sugar markers are slightly outside the normal range"
    return "Blood sugar markers are in the normal range"


def _describe(finding: Finding) -> str:
    unit = f" {finding.unit}" if finding.unit and finding.unit != "%" else finding.unit
    return f"{finding.label} {finding.display_value}{unit} ({finding.note})"


def analyse(text: str) -> Analysis:
    findings = extract_findings(text or "")
    impression = lab_impression(text or "")
    if not findings:
        return Analysis(
            status=UNKNOWN,
            headline="No recognisable lab values were found in this report",
            glycaemic_status=None,
            summary=(
                "CuraNex looks for common diabetes and metabolic tests (glucose, HbA1c, "
                "lipids, kidney markers, BMI, blood pressure). None were found in the "
                "extracted text, so there is nothing to flag. Check the extracted text below."
            ),
            lab_impression=impression,
        )

    abnormal = [f for f in findings if f.status == ABNORMAL]
    borderline = [f for f in findings if f.status == BORDERLINE]
    normal = [f for f in findings if f.status == NORMAL]
    worst = max((f.status for f in findings), key=_SEVERITY.__getitem__)
    total = len(findings)
    headline = {
        NORMAL: f"All {total} values checked are in the healthy range",
        BORDERLINE: f"{len(borderline)} of {total} values are borderline, none clearly abnormal",
        ABNORMAL: f"{len(abnormal)} of {total} values are clearly outside the healthy range",
    }[worst]
    glycaemic = _glycaemic_status(findings)

    concerns = [_describe(f) for f in abnormal + borderline]
    positives = [_describe(f) for f in normal]
    parts = [f"{glycaemic}."] if glycaemic else []
    healthy_groups = []
    for group in (GROUP_GLYCAEMIC, GROUP_LIPIDS, GROUP_KIDNEY, GROUP_BODY):
        in_group = [f for f in findings if f.group == group]
        flagged = [f for f in in_group if f.status != NORMAL]
        if in_group and not flagged:
            healthy_groups.append(group.lower())
            continue
        if glycaemic:  # the sugar markers are already summed up in the first sentence
            flagged = [f for f in flagged if f.key not in _SUGAR_KEYS]
        if flagged:
            items = ", ".join(f"{f.label} {f.display_value} ({f.note})" for f in flagged)
            parts.append(f"{group}: {items}.")
    if healthy_groups:
        parts.append(f"Healthy: {', '.join(healthy_groups)} values are within range.")
    if worst == NORMAL:
        parts.append("Nothing in this report stands out as a concern.")
    else:
        parts.append("Please review the flagged values with a clinician.")

    return Analysis(
        status=worst,
        headline=headline,
        glycaemic_status=glycaemic,
        summary=" ".join(parts),
        positives=positives,
        concerns=concerns,
        findings=findings,
        lab_impression=impression,
    )
