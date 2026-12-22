"""Runs the whole process for every document in a folder."""

import logging

from complaint_processor.grounding import check_contacts, check_numbers
from complaint_processor.ingestion import find_documents, read_document
from complaint_processor.output_writer import save_report, save_result
from complaint_processor.workflow import build_workflow


def process_document(path, workflow):
    """Process one document and return everything we know about it."""
    result = {
        "source_file": path.name,
        "status": "failed",  # changed below if things go well
        "record": None,
        "email": None,
        "summary": None,
        "warnings": [],
        "errors": [],
    }

    try:
        text = read_document(path)
        state = workflow.invoke({"text": text})
    except Exception as error:
        # One bad file must not stop the others, so note the error and return.
        result["errors"].append(str(error))
        return result

    result["record"] = state["record"]
    result["email"] = state.get("email")
    result["summary"] = state.get("summary")

    # Collect any errors from the email and summary steps.
    for key in ["email_error", "summary_error"]:
        if key in state:
            result["errors"].append(state[key])

    # Check the AI's work against the original document.
    result["warnings"] += check_contacts(result["record"], text)
    if result["email"]:
        result["warnings"] += check_numbers(result["email"].body, text, "customer email")
    if result["summary"]:
        facts = result["summary"].case_overview + " " + result["summary"].action_taken
        result["warnings"] += check_numbers(facts, text, "case summary")

    # "partial" means we have the data, but the email or summary failed.
    result["status"] = "partial" if result["errors"] else "success"
    return result


def process_folder(data_folder, output_folder, show_progress=None):
    """Process every document in a folder and save the results.

    "show_progress" is an optional function. The dashboard uses it for its progress bar.
    """
    documents = find_documents(data_folder)
    workflow = build_workflow()
    results = []
    logging.info("Found %s documents in %s", len(documents), data_folder)

    for number, path in enumerate(documents, start=1):
        logging.info("[%s/%s] %s", number, len(documents), path.name)
        result = process_document(path, workflow)

        # Save straight away, so finished work is not lost if the program stops.
        save_result(result, output_folder)
        results.append(result)
        logging.info("  Result: %s", result["status"])

        if show_progress:
            show_progress(number, len(documents), path.name)

    save_report(results, output_folder)
    return results
