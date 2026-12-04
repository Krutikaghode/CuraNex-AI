import pandas as pd
import streamlit as st

from api_client import api_request, fetch_bytes
from ui import DISCLAIMER

METHOD_LABELS = {
    "text": "PDF text layer",
    "ocr": "OCR",
    "mixed": "Text layer + OCR",
    "none": "Not extracted",
}

st.title("📄 Medical Report Analysis")
st.caption(
    "Upload lab reports or scans. Key lab values are read and flagged, and the text is "
    "kept for the assistant."
)
STATUS_STYLE = {
    "normal": ("🟢", "Normal"),
    "borderline": ("🟡", "Borderline"),
    "abnormal": ("🔴", "Abnormal"),
}
SELECTED_KEY = "selected_report_{}"
NARRATIVE_KEY = "report_narratives"


def show_analysis(report_id: int, *, auto_narrative: bool) -> None:
    """Summary, good vs. flagged values and the full results table for one report."""
    analysis, error = api_request("GET", f"/reports/{report_id}/analysis")
    if error:
        st.error(error)
        return

    st.subheader("Report analysis")
    if analysis["status"] == "unknown":
        st.info(f"**{analysis['headline']}.** {analysis['summary']}")
        return

    box = {"normal": st.success, "borderline": st.warning, "abnormal": st.error}
    lines = [f"**{analysis['headline']}.**"]
    if analysis["glycaemic_status"]:
        lines.append(f"{analysis['glycaemic_status']}.")
    box[analysis["status"]](" ".join(lines))

    findings = analysis["findings"]
    counts = {s: sum(f["status"] == s for f in findings) for s in STATUS_STYLE}
    columns = st.columns(3)
    for column, (status, (icon, label)) in zip(columns, STATUS_STYLE.items(), strict=True):
        column.metric(f"{icon} {label}", counts[status])

    good, attention = st.columns(2)
    with good:
        st.markdown("##### ✅ Looks good")
        if analysis["positives"]:
            st.markdown("\n".join(f"- {item}" for item in analysis["positives"]))
        else:
            st.caption("No values in the healthy range.")
    with attention:
        st.markdown("##### ⚠️ Needs attention")
        if analysis["concerns"]:
            flagged = sorted(
                (f for f in findings if f["status"] != "normal"),
                key=lambda f: f["status"] != "abnormal",
            )
            st.markdown(
                "\n".join(
                    f"- {STATUS_STYLE[f['status']][0]} **{f['label']}** "
                    f"{f['display_value']} {f['unit']}".rstrip()
                    + f": {f['note']}"
                    for f in flagged
                )
            )
        else:
            st.caption("Nothing flagged.")

    st.markdown("##### Summary")
    st.write(analysis["summary"])

    # AI narrative from the local LLM: made automatically after an upload, else on request.
    narratives = st.session_state.setdefault(NARRATIVE_KEY, {})
    if report_id not in narratives and (
        auto_narrative or st.button("✨ Write an AI summary", key=f"narrate_{report_id}")
    ):
        with st.spinner("Writing a plain-language summary with the local AI model..."):
            result, narrative_error = api_request(
                "GET", f"/reports/{report_id}/analysis", params={"narrative": "true"}, timeout=180
            )
        narratives[report_id] = result or {"narrative_note": narrative_error}
    if report_id in narratives:
        result = narratives[report_id]
        if result.get("narrative"):
            st.markdown("##### ✨ AI summary")
            st.info(result["narrative"])
            st.caption(f"Written by {result['narrative_model']} from the values above.")
        elif result.get("narrative_note"):
            st.caption(f"{result['narrative_note']} The summary above is rule-based.")

    if analysis["lab_impression"]:
        st.markdown("##### Lab's own impression")
        st.caption(analysis["lab_impression"])

    with st.expander("All values found", expanded=False):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Status": " ".join(STATUS_STYLE[f["status"]]),
                        "Test": f["label"],
                        "Result": f"{f['display_value']} {f['unit']}".strip(),
                        "Healthy range": f["reference"],
                        "Meaning": f["note"],
                        "Group": f["group"],
                    }
                    for f in findings
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )
    st.caption(
        "Flags use common adult screening cut-offs (ADA, NCEP, KDIGO, ACC/AHA, WHO) and may "
        "differ from the lab's own ranges. Educational only, not a diagnosis."
    )


patients, error = api_request("GET", "/patients", params={"limit": 100})
if error:
    st.error(error)
    st.stop()
if not patients:
    st.info("Register a patient first on the Patient Management page.")
    st.stop()

by_id = {p["id"]: p for p in patients}
patient_id = st.selectbox(
    "Patient", options=list(by_id), format_func=lambda pid: f"#{pid} — {by_id[pid]['full_name']}"
)

with st.form("upload_report", clear_on_submit=True):
    uploaded = st.file_uploader(
        "Upload a report (PDF, PNG or JPEG, up to 10 MB)", type=["pdf", "png", "jpg", "jpeg"]
    )
    st.caption("Use synthetic or sample reports only. Do not upload real patient documents.")
    submitted = st.form_submit_button("Upload and extract")

if submitted and uploaded is not None:
    with st.spinner("Extracting text..."):
        report, upload_error = api_request(
            "POST",
            f"/patients/{patient_id}/reports",
            files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)},
            timeout=120,
        )
    if upload_error:
        st.error(upload_error)
    elif report["status"] == "processed":
        st.session_state[SELECTED_KEY.format(patient_id)] = report["id"]
        st.session_state["just_uploaded"] = report["id"]
        st.success(
            f"{report['filename']}: {report['page_count']} page(s) read via "
            f"{METHOD_LABELS[report['extraction_method']]}."
        )
        if report["error"]:
            st.warning(report["error"])
    else:
        st.warning(f"{report['filename']} was stored but no text was extracted: {report['error']}")

reports, list_error = api_request("GET", f"/patients/{patient_id}/reports")
if list_error:
    st.error(list_error)
    st.stop()
if not reports:
    st.info("No reports uploaded for this patient yet.")
    st.stop()


report_ids = [r["id"] for r in reports]
selected_key = SELECTED_KEY.format(patient_id)
if st.session_state.get(selected_key) not in report_ids:
    st.session_state[selected_key] = report_ids[0]
selected_id = st.selectbox(
    "Analyse report",
    options=report_ids,
    key=selected_key,
    format_func=lambda rid: next(
        f"#{r['id']} — {r['filename']}" for r in reports if r["id"] == rid
    ),
)
detail, detail_error = api_request("GET", f"/reports/{selected_id}")
if detail_error:
    st.error(detail_error)
else:
    original = fetch_bytes(f"/reports/{selected_id}/file")
    if original is not None:
        st.download_button(
            "Download original",
            original,
            file_name=detail["filename"],
            mime=detail["content_type"],
        )
    if detail["status"] == "processed":
        show_analysis(
            selected_id, auto_narrative=st.session_state.pop("just_uploaded", None) == selected_id
        )
    with st.expander("Extracted text", expanded=detail["status"] != "processed"):
        st.text_area(
            "Extracted text",
            detail["text"] or "(no text)",
            height=320,
            disabled=True,
            label_visibility="collapsed",
        )

with st.expander(f"All reports for this patient ({len(reports)})"):
    table = pd.DataFrame(
        [
            {
                "ID": r["id"],
                "File": r["filename"],
                "Pages": r["page_count"],
                "Method": METHOD_LABELS[r["extraction_method"]],
                "Status": r["status"].title(),
                "Uploaded": pd.to_datetime(r["created_at"]).strftime("%Y-%m-%d %H:%M"),
            }
            for r in reports
        ]
    )
    st.dataframe(table, hide_index=True, use_container_width=True)

st.caption(DISCLAIMER)
