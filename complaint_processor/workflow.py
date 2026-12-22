"""The three AI steps for one complaint, connected with LangGraph.

    extract --> write_email    (only if it is a complaint)
            --> write_summary  (always)

The email and summary both need the extracted data, so extract runs first.
They do not need each other, so LangGraph runs them at the same time.
"""

import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from complaint_processor.llm import ask_ai
from complaint_processor.prompts import EMAIL_PROMPT, EXTRACT_PROMPT, SUMMARY_PROMPT, add_document
from complaint_processor.schemas import CaseSummary, ComplaintRecord, CustomerEmail


class State(TypedDict, total=False):
    """The data passed between the steps. Each step adds its result to it."""

    text: str
    record: ComplaintRecord
    email: CustomerEmail
    summary: CaseSummary
    email_error: str
    summary_error: str


# --- Nodes: each function is one step ---


def extract(state):
    """Step 1: fill in the complaint form."""
    logging.info("  Extracting data")
    record = ask_ai(EXTRACT_PROMPT, add_document(state["text"]), ComplaintRecord)
    return {"record": record}


def write_email(state):
    """Step 2: write the reply to the customer."""
    logging.info("  Writing customer email")
    try:
        message = add_document(state["text"], state["record"])
        return {"email": ask_ai(EMAIL_PROMPT, message, CustomerEmail)}
    except Exception as error:
        # Save the error instead of crashing, so we still keep the other results.
        return {"email_error": f"Email failed: {error}"}


def write_summary(state):
    """Step 3: write the summary for the manager."""
    logging.info("  Writing case summary")
    try:
        message = add_document(state["text"], state["record"])
        return {"summary": ask_ai(SUMMARY_PROMPT, message, CaseSummary)}
    except Exception as error:
        return {"summary_error": f"Summary failed: {error}"}


# --- Routing: decides what runs after step 1 ---


def choose_next_steps(state):
    """A thank-you note does not need a reply email, only a summary."""
    if state["record"].is_complaint == "Yes":
        return ["write_email", "write_summary"]
    return ["write_summary"]


def build_workflow():
    """Connect the steps together."""
    graph = StateGraph(State)

    graph.add_node("extract", extract)
    graph.add_node("write_email", write_email)
    graph.add_node("write_summary", write_summary)

    graph.add_edge(START, "extract")
    graph.add_conditional_edges("extract", choose_next_steps, ["write_email", "write_summary"])
    graph.add_edge("write_email", END)
    graph.add_edge("write_summary", END)

    return graph.compile()
