# FinSight AI: Finance-Based RAG Chatbot

A conversational financial analysis assistant that answers questions about Apple, Microsoft, and Tesla using hybrid retrieval (vector search and Pandas) with Google Gemini.

## Overview

FinSight AI lets users ask natural-language questions about company financials, including revenue, net income, assets, liabilities, cash flow, and derived ratios.

The application combines two retrieval approaches:

1. **Vector retrieval:** Gemini embeddings are stored in ChromaDB, which retrieves rows relevant to a user's question.
2. **Structured retrieval:** Pandas filters, ranks, averages, and compares numerical data from the Excel workbook.

Google Gemini generates the final response using the retrieved context and calculated results.

## Features

- **Query understanding:** Gemini converts each question into a structured plan containing intent, companies, years, and metrics.
- **Hybrid retrieval:** Combines semantic search through ChromaDB with structured filtering and calculations using Pandas.
- **Multiple query intents:** Supports lookup, comparison, trend, ranking, average, explanation, and general questions.
- **Follow-up context:** Uses the last six valid conversation messages to interpret follow-up questions.
- **Source attribution:** Answers identify the sheets, companies, and years used.
- **Grounded responses:** The prompt instructs the model not to invent figures or provide investment advice.
- **Chat interface:** Flask web application with Markdown rendering, suggested questions, and a new-conversation option.
- **Safe rendering:** Sanitizes model-generated HTML before displaying it in the browser.

## Architecture

```mermaid
flowchart TD
    U[User question] --> F[Flask app<br/>POST /api/chat]
    F --> P[Query planner<br/>Gemini returns JSON plan]
    F --> E[Embed question<br/>gemini-embedding-001]
    E --> V[(ChromaDB<br/>Top-k similar rows)]
    P --> S[Pandas retrieval<br/>Filter, rank, average, trend, compare]
    X[(Excel workbook<br/>3 sheets)] --> S
    V --> G[Answer generator<br/>Gemini]
    S --> G
    P --> G
    H[Chat history] --> G
    G --> R[Answer and sources]
```

## Project Structure

```text
finance_based_rag/
├── app.py                              # Flask server and /api/chat endpoint
├── rag_engine.py                       # Query planning, retrieval, and answer generation
├── ingest.py                           # Excel → documents → embeddings → ChromaDB
├── config.py                           # Environment-based configuration and validation
├── requirements.txt                    # Python dependencies
├── SEC_Financial_Analysis_Final.xlsx   # Source dataset (3 sheets)
├── .env.example                        # Environment variable template
├── .gitignore
├── templates/
│   └── index.html                      # Chat interface (HTML and JavaScript)
├── static/
│   └── style.css                       # Application styling
└── chroma_db/                          # Generated vector store (created by ingest.py)
```

## Dataset

The workbook `SEC_Financial_Analysis_Final.xlsx` contains financial information for **Apple, Microsoft, and Tesla** for fiscal years **2023–2025**. Monetary values are expressed in **USD millions**.

| Sheet | Rows | Contents |
|---|---:|---|
| Financial Analysis | 9 | One row per company per year, including revenue, net income, assets, liabilities, operating cash flow, growth rates, year-over-year changes, net profit margin, liabilities-to-assets ratio, and operating cash flow margin |
| Company Summary | 3 | Per-company averages and overall growth across the period |
| Year-wise Summary | 3 | Aggregated totals and growth for each fiscal year |

Each workbook row is converted into a document. The resulting 15 documents are embedded and stored in ChromaDB.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Flask |
| LLM and embeddings | Google Gemini through the `google-genai` SDK |
| Vector database | ChromaDB (persistent, local) |
| Data processing | Pandas, NumPy, OpenPyXL |
| Configuration | python-dotenv |
| Frontend | HTML, CSS, vanilla JavaScript |
| Markdown rendering and sanitization | marked, DOMPurify |

## Getting Started

### Prerequisites

- Python 3.10 or newer. The project was developed using Python 3.14.
- A Google Gemini API key.

### 1. Clone the repository

Replace the placeholders with your GitHub username and repository name.

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
```

On macOS or Linux:

```bash
source venv/bin/activate
```

On Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file from the example:

```bash
# macOS / Linux
cp .env.example .env

# Windows
copy .env.example .env
```

Open `.env` and set your actual `GEMINI_API_KEY`.

### 5. Build the vector database

```bash
python ingest.py
```

This reads the Excel workbook, creates one document per row, generates embeddings, and stores them in `chroma_db/`.

A successful run should report that 15 documents were stored and ingestion completed.

**Important:** `ingest.py` deletes and rebuilds the ChromaDB collection each time it runs. Run it again whenever the Excel dataset changes.

### 6. Start the application

```bash
python app.py
```

Open the application at:

`http://127.0.0.1:5000`

## Configuration

Settings are read from `.env` by `config.py`.

| Variable | Required | Default | Description |
|---|---|---|---|
| `GEMINI_API_KEY` | Yes | None | Google Gemini API key |
| `GEMINI_CHAT_MODEL` | No | `gemini-3.8-flash` | Model used for query planning and answer generation |
| `GEMINI_EMBEDDING_MODEL` | No | `gemini-embedding-001` | Model used to embed documents and questions |
| `EXCEL_FILE` | No | `SEC_Financial_Analysis_Final.xlsx` | Dataset filename, relative to the project folder |
| `CHROMA_DIR` | No | `chroma_db` | Directory for the persistent vector store |
| `COLLECTION_NAME` | No | `sec_financial_records` | ChromaDB collection name |

The retrieval depth is configured in `config.py` using `TOP_K = 5`, which sets the number of vector results retrieved per question.

The application is designed to stop with a clear error if the API key is missing or the Excel workbook cannot be found.

## Usage

Start the application and ask questions such as:

| Intent | Example question |
|---|---|
| Lookup | What was Apple's net income in 2024? |
| Compare | Compare Microsoft's and Apple's revenue. |
| Rank | Which company had the highest net income in 2025? |
| Trend | Show Tesla's revenue trend over the years. |
| Average | What is the average operating cash flow for each company? |
| Explain | Explain Tesla's financial performance. |
| Follow-up | And what about Microsoft? |

Each answer includes a **Sources** line identifying the sheets, companies, and years used.

## API Reference

### `POST /api/chat`

Accepts a user's question and optional conversation history.

**Request body**

```json
{
  "message": "Compare Microsoft's and Apple's revenue",
  "history": [
    {
      "role": "user",
      "content": "Explain Tesla's financial performance"
    },
    {
      "role": "assistant",
      "content": "..."
    }
  ]
}
```

| Field | Type | Description |
|---|---|---|
| `message` | string | User's question (required) |
| `history` | array | Previous messages with `role` (`user` or `assistant`) and `content`. Only the last six valid messages are used. |

**Successful response (`200`)**

```json
{
  "answer": "Markdown-formatted answer...",
  "sources": [
    {
      "sheet": "Financial Analysis",
      "company": "Apple",
      "year": 2024
    },
    {
      "sheet": "Company Summary",
      "company": "Structured data",
      "year": ""
    }
  ]
}
```

**Error responses**

| Status | Meaning |
|---|---|
| `400` | Empty question |
| `500` | Internal server error. Details are printed in the server terminal. |

## How the RAG Pipeline Works

Each request is processed by `rag_engine.answer_question()` in five steps:

1. **Question understanding:** Gemini creates a JSON query plan containing the intent, companies, years, and metrics. Supported intents are `lookup`, `compare`, `trend`, `rank`, `average`, `explain`, and `general`. Extracted companies, years, and metrics are validated against predefined allowed lists.
2. **Vector retrieval:** The question is embedded, and ChromaDB returns the top-k most similar rows with their metadata.
3. **Structured retrieval:** Pandas filters the workbook by the planned companies and years, then calculates the relevant rankings, averages, trends, or comparisons.
4. **Answer generation:** Gemini receives the question, query plan, Pandas results, vector context, and recent conversation history. It is instructed to use only the supplied figures, identify unavailable data, avoid investment advice, and state units clearly.
5. **Source collection:** The application collects the vector search results and structured sheet references used to prepare the response.

## Customization

### Add a company or fiscal year

1. Add the relevant rows to the Excel workbook.
2. Update `AVAILABLE_COMPANIES` and `AVAILABLE_YEARS` in `rag_engine.py`.
3. Update the company and year lists in the planner prompt inside `create_query_plan()`.
4. Run `python ingest.py` again.

### Add a financial metric

1. Add the metric column to the Financial Analysis sheet.
2. Add it to `AVAILABLE_METRICS` and the `metric_columns` mapping in `calculate_financial_insights()`.
3. Rebuild the vector database by running `python ingest.py`.

### Use another dataset

Update `required_sheets` in `ingest.py` and the sheet names loaded in `rag_engine.py` to match the new workbook.

### Tune retrieval and generation

Change `TOP_K` in `config.py` to adjust vector retrieval depth. Model temperature and token limits can be adjusted in `rag_engine.py`.

## Limitations

- The included dataset covers three companies and three fiscal years. Company, year, and metric validation lists are currently hardcoded.
- Each Excel row is embedded as one document. Very large workbooks may require chunking and batch-processing changes.
- The Excel workbook and ChromaDB are loaded at application startup. Restart the application after re-ingesting the data.
- Conversation history is stored in the browser and is not persisted between sessions.
- Answer quality depends on the supplied workbook. Financial figures should be checked against official SEC filings before being relied upon.

## Troubleshooting

| Problem | Possible cause or fix |
|---|---|
| `GEMINI_API_KEY is missing` | Create `.env` from `.env.example` and add your API key. |
| Excel file not found | Check `EXCEL_FILE` in `.env` and confirm that the workbook exists in the project directory. |
| ChromaDB collection does not exist | Run `python ingest.py` before starting the application. |
| Required Excel sheet is missing | Confirm that the workbook contains `Financial Analysis`, `Company Summary`, and `Year-wise Summary`. |
| Gemini model not found or returns 404 | Set `GEMINI_CHAT_MODEL` to a model available to your API key. |
| Chat reports an unexpected error | Check the terminal running `python app.py` for the full error details. |
| Embedding dimension mismatch | Run `python ingest.py` again after changing the embedding model. |
| Markdown does not render | The interface loads `marked` and `DOMPurify` from a CDN. Check your internet connection. |

## Security Notes

- **Never commit `.env`.** It should remain excluded through `.gitignore`. Share `.env.example` instead.
- The Flask application is configured with `debug=True` and binds to `127.0.0.1` for local development. Disable debug mode and use a production server before deployment.
- The API endpoint does not include authentication or rate limiting. Add both before exposing the application publicly.
- If an API key is accidentally committed, rotate it through Google AI Studio. Deleting the file alone does not invalidate the key.

## Disclaimer

This project is for educational and informational purposes only. It does not provide investment advice. Responses are generated by an AI model using the supplied dataset and may contain errors.
