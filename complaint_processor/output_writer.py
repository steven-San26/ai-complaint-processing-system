"""Saves the results as files."""

import csv
import json

from complaint_processor.config import COMPANY_NAME, TEAM_NAME

REPORT_COLUMNS = [
    "source_file",
    "processing_status",
    "customer_name",
    "email",
    "phone_number",
    "product_or_service",
    "complaint_category",
    "is_complaint",
    "escalation_required",
    "supporting_document_available",
    "case_status",
    "issue_description",
    "resolution_provided",
    "recommended_next_action",
    "warnings",
    "errors",
]


def format_email(result):
    """Put the full email together. The AI wrote the text; we add the address and signature."""
    email = result["email"]
    if email is None:
        return ""
    send_to = result["record"].email or "[no email address in document]"
    return (
        f"To: {send_to}\n"
        f"Subject: {email.subject}\n\n"
        f"{email.greeting}\n\n"
        f"{email.body}\n\n"
        f"Kind regards,\n{TEAM_NAME}\n{COMPANY_NAME}\n"
    )


def format_summary(result):
    """Put the summary together, with a heading for each part."""
    summary = result["summary"]
    if summary is None:
        return ""
    return (
        f"## Case overview\n{summary.case_overview}\n\n"
        f"## Key issue\n{summary.key_issue}\n\n"
        f"## Action taken\n{summary.action_taken}\n\n"
        f"## Current status\n{summary.current_status}\n\n"
        f"## Recommended next action (AI suggestion)\n{summary.recommended_next_action}\n"
    )


def make_report_row(result):
    """Turn one result into one row of the final report."""
    row = {column: "" for column in REPORT_COLUMNS}

    if result["record"]:
        row.update(result["record"].model_dump())
    if result["summary"]:
        row["recommended_next_action"] = result["summary"].recommended_next_action

    row["source_file"] = result["source_file"]
    row["processing_status"] = result["status"]
    row["warnings"] = " | ".join(result["warnings"])
    row["errors"] = " | ".join(result["errors"])

    # Excel runs text that starts with "=" as a formula. Adding ' keeps it as text.
    for column, value in row.items():
        if isinstance(value, str) and value.startswith("="):
            row[column] = "'" + value
    return row


def save_file(path, content):
    """Save the content. If there is none, delete any old file from an earlier run."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if content:
        path.write_text(content, encoding="utf-8")
    else:
        path.unlink(missing_ok=True)


def save_result(result, folder):
    """Save the data, email and summary for one complaint."""
    # complaint_003.txt becomes complaint_003_txt, so it can't clash with complaint_003.pdf.
    name = result["source_file"].replace(".", "_")

    data = ""
    if result["record"]:
        data = json.dumps(result["record"].model_dump(), indent=2, ensure_ascii=False)

    save_file(folder / "structured_data" / f"{name}.json", data)
    save_file(folder / "customer_emails" / f"{name}.txt", format_email(result))
    save_file(folder / "case_summaries" / f"{name}.md", format_summary(result))


def save_report(results, folder):
    """Save one CSV file with a row for every document."""
    folder.mkdir(parents=True, exist_ok=True)
    # "utf-8-sig" makes Excel show symbols like the rupee sign correctly.
    with open(folder / "final_report.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=REPORT_COLUMNS)
        writer.writeheader()
        for result in results:
            writer.writerow(make_report_row(result))
