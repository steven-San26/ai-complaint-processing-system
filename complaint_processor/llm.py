"""Sends requests to Gemini."""

import logging
import time

from google import genai

from complaint_processor.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    MAX_TRIES,
    PAUSE_SECONDS,
    TIMEOUT_SECONDS,
)

# Errors that trying again will not fix, such as a wrong key or model name.
PERMANENT_ERRORS = [400, 401, 403, 404]


def ask_ai(instructions, message, form):
    """Send a request to Gemini and return the filled-in form.

    "form" is one of the classes from schemas.py.
    """
    # The SDK counts the timeout in milliseconds.
    client = genai.Client(api_key=GEMINI_API_KEY, http_options={"timeout": TIMEOUT_SECONDS * 1000})

    for attempt in range(1, MAX_TRIES + 1):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=message,
                config={
                    "system_instruction": instructions,
                    # Ask for JSON that matches our form, not free text.
                    "response_mime_type": "application/json",
                    "response_json_schema": form.model_json_schema(),
                },
            )
            # Pydantic checks the answer here. A wrong answer causes an error.
            answer = form.model_validate_json(response.text or "")
            time.sleep(PAUSE_SECONDS)
            return answer

        except Exception as error:
            code = getattr(error, "code", None)
            if code in PERMANENT_ERRORS or attempt == MAX_TRIES:
                raise
            # Wait longer after each failed try: 5, 10, then 20 seconds.
            wait = 5 * 2 ** (attempt - 1)
            reason = code or type(error).__name__
            logging.warning("AI call failed (%s). Trying again in %s seconds.", reason, wait)
            time.sleep(wait)
