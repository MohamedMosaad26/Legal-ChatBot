import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

LABOR_PDF = BASE_DIR / "data" / "raw" / "labor_law_2025.pdf"
SOURCE_CSV = BASE_DIR / "data" / "raw" / "all_legal_articles.csv"
ARTICLES_CSV = BASE_DIR / "data" / "processed" / "articles.csv"
FAISS_INDEX = BASE_DIR / "index" / "faiss.index"
CHAT_DB = BASE_DIR / "data" / "chat_history.db"

LABOR_SOURCE = "قانون العمل المصري رقم 14 لسنة 2025"
CONSTITUTION_SOURCE = "الدستور المصري"

EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
TOP_K = 3

LLM_URL = os.getenv("LLM_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/") + "/chat/completions"
API_KEY = os.getenv("OPENROUTER_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "google/gemma-4-31b-it")
TEMPERATURE = 0.1
MAX_TOKENS = 600
