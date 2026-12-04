"""An optional plain-language summary of a report analysis, written by the local LLM.

The model sees only the structured findings CuraNex extracted (names, values, flags),
never the raw report text, so instructions hidden in an uploaded document cannot reach it.
If the LLM is not running, callers fall back to the rule-based summary.
"""

from app.rag.llm import LLMProvider, LLMUnavailableError
from app.reports.analysis import Analysis

SYSTEM_PROMPT = """You are CuraNex, an educational assistant. You explain one lab report's \
results to a patient in plain language.

Rules:
1. Use ONLY the findings listed. Do not invent values or tests.
2. Write 3 to 5 short sentences: first the overall picture, then what looks good, then \
what needs attention and why it matters in general terms.
3. Do not diagnose, do not prescribe medicine and do not give doses. You may mention \
general healthy habits and suggest discussing results with a clinician.
4. Do not use headings, lists or markdown.
"""


def build_prompt(analysis: Analysis) -> str:
    lines = [
        f"- {f.label}: {f.display_value} {f.unit} (reference {f.reference}) -> {f.status}, {f.note}"
        for f in analysis.findings
    ]
    context = [f"Overall: {analysis.headline}."]
    if analysis.glycaemic_status:
        context.append(f"{analysis.glycaemic_status}.")
    return "Findings:\n" + "\n".join(lines) + "\n\n" + " ".join(context)


def narrate(analysis: Analysis, llm: LLMProvider) -> tuple[str | None, str | None]:
    """Return (narrative, note). The narrative is None when no LLM summary is available."""
    if not analysis.findings:
        return None, None
    if llm.name == "fake":
        return None, "AI narrative is off (CURANEX_LLM_PROVIDER=fake)."
    try:
        text = llm.chat(SYSTEM_PROMPT, build_prompt(analysis)).strip()
    except LLMUnavailableError as error:
        return None, f"AI narrative unavailable: {error}"
    return (text or None), None
