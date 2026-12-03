
import os
from pathlib import Path
from dotenv import load_dotenv

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

CHAT_MODEL = os.getenv(
    "GEMINI_CHAT_MODEL",
    "gemini-3.8-flash"
)

EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001"
)

EXCEL_FILE = BASE_DIR / os.getenv(
    "EXCEL_FILE",
    "SEC_Financial_Analysis_Final.xlsx"
)

CHROMA_DIR = BASE_DIR / os.getenv(
    "CHROMA_DIR",
    "chroma_db"
)

COLLECTION_NAME = os.getenv(
    "COLLECTION_NAME",
    "sec_financial_records"
)

TOP_K = 5

# Validate API key
if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY is missing. Check your .env file."
    )

# Validate Excel file
if not EXCEL_FILE.exists():
    raise FileNotFoundError(
        f"Excel file not found: {EXCEL_FILE}"
    )
