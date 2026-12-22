# Customer Complaint & Case Processing System

IIT Patna GenAI Development Program - Final Project (Project 1)

## Problem statement

Successful companies that sell directly to consumers often deal with a large client base. Many things can go wrong during shipment, such as an item not being delivered or arriving damaged.

These companies offer customer care so that users can reach out and voice their concerns. However, users are not always aware of the format in which to raise them, and may send long paragraphs describing the situation. They may also send their concerns by email with different types of documents attached.

It becomes time-consuming for the customer service team to read each problem, reach out to their valued customers and then raise the concerns with the right superiors.

## Solution overview

The solution is an app that reads complaint documents and understands what they say, whether they arrive as PDF, Word or text files.

For each complaint, it:

1. picks out the key details and categorises the type of problem
2. drafts a reply to the customer
3. writes a case summary and recommends the next action

It then gives the customer care representative an overall view of all the cases, so they can review them and do the needful.

## Architecture

![Architecture diagram](architecture.png)

## Technology stack

| Technology | Used for |
|---|---|
| Python | Main language |
| Google Gemini | The AI model |
| LangGraph | Running the AI steps in order and in parallel |
| Pydantic | Checking the AI's answers against a fixed form |
| pypdf, python-docx | Reading PDF and Word files |
| Streamlit, pandas | Dashboard |
| pytest | Automatic tests |

## Project structure

```text
├── main.py                 Runs the project from the terminal
├── app.py                  Dashboard
├── complaint_processor/
│   ├── config.py           Settings
│   ├── ingestion.py        Finds and reads the documents
│   ├── schemas.py          Forms the AI fills in
│   ├── prompts.py          Instructions for the AI
│   ├── llm.py              Sends requests to Gemini
│   ├── workflow.py         The three AI steps
│   ├── grounding.py        Checks the AI's answers
│   ├── output_writer.py    Saves the results
│   └── batch.py            Processes every document
├── data/                   Sample complaints
├── sample_output/          Results for the sample complaints
└── tests/                  Automatic tests
```

## Setup

You need Python 3.11 or newer and a Gemini API key from Google AI Studio.

In PowerShell, inside the project folder:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and add your key after `GEMINI_API_KEY=`.

## Environment variables

| Variable | Meaning |
|---|---|
| GEMINI_API_KEY | Your Gemini API key (required) |
| GEMINI_MODEL | The Gemini model to use. The default is gemini-3.5-flash-lite |

## How to run

Open the dashboard:

```powershell
.venv\Scripts\python -m streamlit run app.py
```

Or run it from the terminal:

```powershell
.venv\Scripts\python main.py
```

Run the tests:

```powershell
.venv\Scripts\python -m pytest
```

## Sample inputs and outputs

The `data` folder has 9 made-up documents: 7 complaints, 1 thank-you note and 1 broken file to show the error handling.

The results are in the `sample_output` folder. Each complaint gets its extracted details, a customer email and a case summary. `final_report.csv` has all the cases in one table.

For example, these are some of the details from `complaint_003.txt`:

| Field | Value |
|---|---|
| Customer name | Fathima Rasheed |
| Complaint category | Billing |
| Resolution provided | Not stated |
| Escalation required | Yes |
| Case status | Open |

## Key design decisions

- Every complaint is turned into the same form, so the customer, email address, issue and status of each case can be viewed from a top-level perspective.
- AI tends to hallucinate at times or create values by itself, so the code compares contact details and numbers with the original document.
- The AI work is split into three steps. If the email or summary fails, the other results are still saved.
- The email and summary do not depend on each other, so they run at the same time.

## Limitations

- It cannot read scanned documents or photos.
- It does not connect to an email inbox. Files are read from a folder or uploaded.
- A person should read every email before it is sent.
- Gemini was often busy during testing, so I switched to the flash-lite model. Large batches are slow on the free limit.