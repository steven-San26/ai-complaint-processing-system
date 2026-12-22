"""All the settings for the project, in one place."""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

# Read the .env file, so the API key never has to be written in the code.
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# How many times to try an AI call before giving up.
MAX_TRIES = 4
# Pause after each AI call, to stay under Gemini's free limit.
PAUSE_SECONDS = 6
# Stop waiting for an answer after this long.
TIMEOUT_SECONDS = 60

# Longer documents are rejected.
MAX_CHARACTERS = 40000

# These go at the bottom of every customer email.
COMPANY_NAME = "Trivanta Retail"
TEAM_NAME = "Customer Care Team"

DATA_FOLDER = Path("data")
OUTPUT_FOLDER = Path("output")
LOG_FOLDER = Path("logs")


def setup_logging():
    """Show messages in the terminal and also save them in logs/app.log."""
    LOG_FOLDER.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(),  # the terminal
            logging.FileHandler(LOG_FOLDER / "app.log", encoding="utf-8"),
        ],
    )
    # These libraries print a lot of messages, so only show their warnings.
    for name in ["httpx", "httpx2", "google_genai"]:
        logging.getLogger(name).setLevel(logging.WARNING)
