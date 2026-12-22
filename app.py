"""The dashboard. Start it with: streamlit run app.py"""

import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from complaint_processor.batch import process_folder
from complaint_processor.config import (
    DATA_FOLDER,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OUTPUT_FOLDER,
    setup_logging,
)
from complaint_processor.ingestion import find_documents
from complaint_processor.output_writer import format_email, format_summary, make_report_row

ICONS = {"success": "✅", "partial": "⚠️", "failed": "❌"}


def run(uploads):
    """Process the uploaded files, or the data folder if nothing was uploaded."""
    bar = st.progress(0.0, text="Starting…")

    def show_progress(done, total, name):
        bar.progress(done / total, text=f"{done} of {total}: {name}")

    if uploads:
        # Uploaded files are only in memory, so save them in a temporary folder first.
        with tempfile.TemporaryDirectory() as temp:
            for upload in uploads:
                (Path(temp) / Path(upload.name).name).write_bytes(upload.getvalue())
            results = process_folder(Path(temp), OUTPUT_FOLDER, show_progress)
    else:
        results = process_folder(DATA_FOLDER, OUTPUT_FOLDER, show_progress)

    bar.empty()
    return results


def show_overview(results):
    """The four numbers at the top, the table and the download button."""
    records = [result["record"] for result in results if result["record"]]
    complaints = [record for record in records if record.is_complaint == "Yes"]
    escalations = [record for record in records if record.escalation_required == "Yes"]
    failed = [result for result in results if result["status"] == "failed"]

    columns = st.columns(4)
    columns[0].metric("Documents", len(results))
    columns[1].metric("Complaints", len(complaints))
    columns[2].metric("Need escalation", len(escalations))
    columns[3].metric("Failed", len(failed))

    report = pd.DataFrame([make_report_row(result) for result in results])
    main_columns = [
        "source_file",
        "processing_status",
        "customer_name",
        "complaint_category",
        "escalation_required",
        "case_status",
    ]
    st.dataframe(report[main_columns], hide_index=True, width="stretch")
    st.download_button(
        "Download full report (CSV)",
        report.to_csv(index=False).encode("utf-8-sig"),
        file_name="final_report.csv",
    )


def show_case(result):
    """The details of one complaint, in three tabs."""
    for error in result["errors"]:
        st.error(error)
    for warning in result["warnings"]:
        st.warning(warning)
    if result["record"] is None:
        return  # the file failed, so there is nothing else to show

    data_tab, email_tab, summary_tab = st.tabs(["Extracted data", "Customer email", "Case summary"])

    with data_tab:
        rows = []
        for field, value in result["record"].model_dump().items():
            # "customer_name" becomes "Customer name"
            rows.append({"Field": field.replace("_", " ").capitalize(), "Value": value or "Not stated"})
        st.table(pd.DataFrame(rows).set_index("Field"))

    with email_tab:
        if result["email"]:
            st.caption("Draft only. Review it before sending.")
            st.text(format_email(result))
        elif result["record"].is_complaint == "No":
            st.info("This document is not a complaint, so no reply email was needed.")

    with summary_tab:
        # "####" makes the headings smaller than "##".
        st.markdown(format_summary(result).replace("## ", "#### "))


# --- The page starts here. Streamlit runs this again after every click. ---

setup_logging()
st.set_page_config(page_title="Complaint Processing", page_icon="📋", layout="wide")
st.title("Customer Complaint & Case Processing")

if not GEMINI_API_KEY:
    st.error("No API key found. Add GEMINI_API_KEY to your .env file.")
    st.stop()
if not DATA_FOLDER.exists():
    st.error(f"The {DATA_FOLDER} folder is missing.")
    st.stop()

with st.sidebar:
    st.header("Run a batch")
    uploads = st.file_uploader(
        "Upload documents (optional)", type=["txt", "pdf", "docx"], accept_multiple_files=True
    )
    if uploads:
        st.caption(f"Ready to process: {len(uploads)} uploaded")
    else:
        st.caption(f"Ready to process: {len(find_documents(DATA_FOLDER))} in {DATA_FOLDER}/")

    if st.button("Process documents", type="primary", width="stretch"):
        # session_state remembers the results when the page runs again.
        st.session_state["results"] = run(uploads)
    st.caption(f"Model: {GEMINI_MODEL}")

results = st.session_state.get("results")
if results:
    show_overview(results)
    st.subheader("Case details")
    names = [f"{ICONS[result['status']]} {result['source_file']}" for result in results]
    selected = st.selectbox("Document", names)
    show_case(results[names.index(selected)])
else:
    st.info("Select **Process documents** in the sidebar to begin.")
