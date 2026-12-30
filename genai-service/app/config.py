from pathlib import Path

# the genai-service/ folder, wherever the program is started from
SERVICE_DIR = Path(__file__).resolve().parents[1]

CHROMA_DIR = SERVICE_DIR / "chroma_db"
COLLECTION_NAME = "smart_contract_kb"
ENV_FILE = SERVICE_DIR / ".env"
