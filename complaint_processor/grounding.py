"""Checks whether the AI made something up, by comparing with the original text."""

import re


def only_digits(text):
    """'+91 90000 11103' becomes '919000011103'."""
    return "".join(character for character in text if character.isdigit())


def find_numbers(text):
    """Return every number with two or more digits. '2,499' is treated as '2499'."""
    numbers = re.findall(r"\d+", text.replace(",", ""))
    # "00" is only the end of an amount like 2499.00, so ignore it.
    return {number for number in numbers if len(number) >= 2 and number != "00"}


def check_contacts(record, text):
    """Remove an email or phone number that is not in the original document."""
    warnings = []

    # A PDF can split an email over two lines, so compare without any spaces.
    text_without_spaces = "".join(text.split()).lower()
    if record.email and record.email.strip().lower() not in text_without_spaces:
        record.email = None
        warnings.append("Removed an email address that was not in the document.")

    if record.phone_number and only_digits(record.phone_number) not in only_digits(text):
        record.phone_number = None
        warnings.append("Removed a phone number that was not in the document.")

    return warnings


def check_numbers(ai_text, text, label):
    """Warn about numbers the AI wrote that are not in the original document."""
    # Subtracting sets leaves only the numbers that are missing from the document.
    new_numbers = find_numbers(ai_text) - find_numbers(text)
    if new_numbers:
        return [f"Check the {label}. Not in the document: {', '.join(sorted(new_numbers))}"]
    return []
