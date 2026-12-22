"""Finds the complaint files and gets the text out of them."""

import logging

from docx import Document
from docx.table import Table
from pypdf import PdfReader

from complaint_processor.config import MAX_CHARACTERS

SUPPORTED_TYPES = [".txt", ".pdf", ".docx"]


def find_documents(folder):
    """Return a list of the files we can read, in name order."""
    documents = []
    for path in sorted(folder.iterdir()):
        # Skip hidden files, and the "~$" files Word makes while a document is open.
        if not path.is_file() or path.name.startswith((".", "~$")):
            continue
        if path.suffix.lower() in SUPPORTED_TYPES:
            documents.append(path)
        else:
            logging.warning("Skipping unsupported file: %s", path.name)
    return documents


def read_pdf(path):
    """Get the text from every page and join it together."""
    pages = []
    for page in PdfReader(path).pages:
        pages.append(page.extract_text())
    return "\n".join(pages)


def read_docx(path):
    """Read a Word file from top to bottom, including its tables."""
    lines = []
    for block in Document(str(path)).iter_inner_content():
        if isinstance(block, Table):
            # Turn each table row into one line, like "Customer Name: Rahul Nair".
            for row in block.rows:
                cells = [cell.text.strip() for cell in row.cells]
                lines.append(": ".join(cells))
        else:
            lines.append(block.text)
    return "\n".join(lines)


def read_document(path):
    """Read one file. Gives a clear error if there is a problem with it."""
    file_type = path.suffix.lower()
    try:
        if file_type == ".pdf":
            text = read_pdf(path)
        elif file_type == ".docx":
            text = read_docx(path)
        else:
            text = path.read_text(encoding="utf-8")
    except Exception as error:
        raise ValueError(f"Could not read file: {error}")

    # Scanned PDFs are only pictures, so they end up with no text.
    if not text.strip():
        raise ValueError("No text found. The file may be empty or a scanned image.")
    if len(text) > MAX_CHARACTERS:
        raise ValueError(f"The file is too long. The limit is {MAX_CHARACTERS} characters.")
    return text.strip()
