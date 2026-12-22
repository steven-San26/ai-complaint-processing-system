"""Run the project from the terminal.

    python main.py                  saves the results in output/
    python main.py sample_output    saves the results in sample_output/
"""

import sys
from pathlib import Path

from complaint_processor.batch import process_folder
from complaint_processor.config import DATA_FOLDER, GEMINI_API_KEY, OUTPUT_FOLDER, setup_logging


def main():
    setup_logging()

    if not GEMINI_API_KEY:
        print("No API key found. Add GEMINI_API_KEY to your .env file.")
        return
    if not DATA_FOLDER.exists():
        print(f"The {DATA_FOLDER} folder is missing.")
        return

    # Use the folder typed after "main.py", if there is one.
    output_folder = Path(sys.argv[1]) if len(sys.argv) > 1 else OUTPUT_FOLDER
    results = process_folder(DATA_FOLDER, output_folder)

    statuses = [result["status"] for result in results]
    print(f"\nProcessed {len(results)} document(s)")
    print(
        f"  Success: {statuses.count('success')}"
        f"  Partial: {statuses.count('partial')}"
        f"  Failed: {statuses.count('failed')}"
    )
    for result in results:
        for message in result["errors"] + result["warnings"]:
            print(f"  - {result['source_file']}: {message}")
    print(f"Results saved in: {output_folder}")


if __name__ == "__main__":
    main()
