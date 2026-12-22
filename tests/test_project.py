"""Automatic tests. They use a fake AI, so they are free and need no API key.

Run them with: python -m pytest
"""

import pytest
from pydantic import ValidationError

from complaint_processor import workflow
from complaint_processor.batch import process_folder
from complaint_processor.grounding import check_contacts, check_numbers
from complaint_processor.ingestion import read_document
from complaint_processor.schemas import CaseSummary, ComplaintRecord, CustomerEmail

COMPLAINT = "Name: Asha Pillai\nEmail: asha@example.com\nPhone: +91 90000 22201\nRefund of Rs. 1,500 not received."


def make_record(**changes):
    """A filled-in form for the tests. Pass a field to change it."""
    values = {
        "customer_name": "Asha Pillai",
        "email": "asha@example.com",
        "phone_number": "+91 90000 22201",
        "product_or_service": None,
        "complaint_category": "Refund",
        "issue_description": "Refund not received.",
        "resolution_provided": None,
        "is_complaint": "Yes",
        "escalation_required": "No",
        "supporting_document_available": "No",
        "case_status": "Open",
    }
    values.update(changes)
    return ComplaintRecord(**values)


def fake_ai(instructions, message, form):
    """Gives fixed answers, like a very predictable AI."""
    if form is ComplaintRecord:
        return make_record(is_complaint="No" if "Thank you" in message else "Yes")
    if form is CustomerEmail:
        return CustomerEmail(subject="Your refund", greeting="Dear Asha,", body="We are checking it.")
    return CaseSummary(
        case_overview="Refund case.",
        key_issue="Refund missing.",
        action_taken="No action recorded.",
        current_status="Open",
        recommended_next_action="Check the payment.",
    )


def test_form_rejects_unknown_category():
    with pytest.raises(ValidationError):
        make_record(complaint_category="Something else")


def test_empty_file_gives_clear_error(tmp_path):
    file = tmp_path / "empty.txt"
    file.write_text("")
    with pytest.raises(ValueError, match="No text found"):
        read_document(file)


def test_made_up_email_is_removed():
    record = make_record(email="fake@example.com")
    warnings = check_contacts(record, COMPLAINT)
    assert record.email is None
    assert len(warnings) == 1


def test_real_contacts_are_kept():
    record = make_record()
    assert check_contacts(record, COMPLAINT) == []
    assert record.email == "asha@example.com"


def test_made_up_amount_gives_warning():
    assert check_numbers("We refunded Rs. 1500.00", COMPLAINT, "email") == []
    assert "2000" in check_numbers("We refunded Rs. 2,000", COMPLAINT, "email")[0]


def test_bad_file_does_not_stop_the_batch(tmp_path, monkeypatch):
    monkeypatch.setattr(workflow, "ask_ai", fake_ai)
    data, output = tmp_path / "data", tmp_path / "output"
    data.mkdir()
    (data / "bad.pdf").write_bytes(b"not a real pdf")
    (data / "good.txt").write_text(COMPLAINT)
    (data / "thanks.txt").write_text(COMPLAINT + "\nThank you!")

    results = process_folder(data, output)

    assert [result["status"] for result in results] == ["failed", "success", "success"]
    assert (output / "customer_emails" / "good_txt.txt").exists()
    assert not (output / "customer_emails" / "thanks_txt.txt").exists()
    assert (output / "final_report.csv").exists()


def test_data_is_kept_if_the_email_fails(tmp_path, monkeypatch):
    def broken_email_ai(instructions, message, form):
        if form is CustomerEmail:
            raise RuntimeError("Gemini is busy")
        return fake_ai(instructions, message, form)

    monkeypatch.setattr(workflow, "ask_ai", broken_email_ai)
    (tmp_path / "good.txt").write_text(COMPLAINT)
    result = process_folder(tmp_path, tmp_path / "output")[0]

    assert result["status"] == "partial"
    assert result["record"] is not None
    assert result["summary"] is not None
