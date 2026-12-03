import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://retail_app:retail_pw@localhost:5432/retail")
READONLY_DATABASE_URL = os.getenv("READONLY_DATABASE_URL", "postgresql://chatbot_ro:chatbot_ro_pw@localhost:5432/retail")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()  # ollama | openai | none
# OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
# OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")


LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "60"))

print(f"LLM_PROVIDER: {LLM_PROVIDER}")
print(f"LLM_BASE_URL: {LLM_BASE_URL}")
print(f"LLM_API_KEY: {'set' if LLM_API_KEY else 'NOT SET'}")
print(f"LLM_MODEL: {LLM_MODEL}")


KB_PATH = Path(os.getenv("KB_PATH", BASE_DIR / "knowledge" / "knowledge_base.md"))
LOG_DIR = Path(os.getenv("LOG_DIR", BASE_DIR / "logs"))

MAX_ROWS = 100
STATEMENT_TIMEOUT_MS = 5000
HISTORY_TURNS = 6
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
