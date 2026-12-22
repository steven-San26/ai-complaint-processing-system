"""The forms the AI has to fill in.

Pydantic checks every answer. If the AI leaves out a field or picks an option
that is not in the list, the answer is rejected.
"""

from typing import Literal

from pydantic import BaseModel, Field

# Literal works like a dropdown list: only these options are allowed.
YesNo = Literal["Yes", "No"]
Category = Literal[
    "Billing", "Delivery", "Product Quality", "Refund", "Service", "Warranty", "Technical", "Other"
]
CaseStatus = Literal["Open", "In Progress", "Pending Customer", "Resolved", "Closed", "Unknown"]


class ComplaintRecord(BaseModel):
    """Form 1: the facts from the complaint.

    "str | None" means text or blank, so the AI does not have to guess.
    The descriptions are sent to the AI to explain what goes in each field.
    """

    customer_name: str | None = Field(description="Customer's full name, or null if not stated.")
    email: str | None = Field(description="Customer's email address exactly as written, or null.")
    phone_number: str | None = Field(description="Customer's phone number exactly as written, or null.")
    product_or_service: str | None = Field(description="Product or service involved, or null.")
    complaint_category: Category = Field(description="The single best category for the main issue.")
    issue_description: str = Field(description="Factual description of the issue in 1-3 sentences.")
    resolution_provided: str | None = Field(
        description="Action already taken by the company, or null if none is stated."
    )
    is_complaint: YesNo = Field(
        description="Yes if the customer reports a problem; No for praise or a general enquiry."
    )
    escalation_required: YesNo = Field(
        description="Yes if the document says the case is escalated, or mentions a safety risk, "
        "a legal threat, or repeated failed attempts to resolve it."
    )
    supporting_document_available: YesNo = Field(
        description="Yes only if the document mentions an attachment, photo, receipt or similar proof."
    )
    case_status: CaseStatus = Field(description="Current status based only on the document.")


class CustomerEmail(BaseModel):
    """Form 2: the reply to the customer. Our code adds the signature later."""

    subject: str = Field(description="Short, specific subject line.")
    greeting: str = Field(description="Greeting using the customer's name, or 'Dear Customer,'.")
    body: str = Field(description="Email body in short paragraphs, with no greeting or signature.")


class CaseSummary(BaseModel):
    """Form 3: the summary for the manager."""

    case_overview: str = Field(description="One or two sentences giving the context of the case.")
    key_issue: str = Field(description="The core problem in one sentence.")
    action_taken: str = Field(description="What has been done, or 'No action recorded.'")
    current_status: str = Field(description="Where the case stands now.")
    recommended_next_action: str = Field(description="One practical next step for the team.")
