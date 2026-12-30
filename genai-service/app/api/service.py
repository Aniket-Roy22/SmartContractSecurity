"""Connects the routes to the existing RAG code in ask_rag.py and audit.py.

ask_rag and audit are imported only when needed: importing them loads the embedding
model and creates the Chroma store if it does not exist.
"""

import logging
import os

from config import CHROMA_DIR, COLLECTION_NAME

logger = logging.getLogger(__name__)


class ServiceError(Exception):
    def __init__(self, status_code, code, detail):
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.detail = detail


def count_documents():
    """Number of chunks in the knowledge base. Never creates the store or the collection."""
    if not (CHROMA_DIR / "chroma.sqlite3").is_file():
        return 0
    try:
        import chromadb

        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        return client.get_collection(COLLECTION_NAME).count()
    except Exception:
        logger.exception("Could not read the knowledge base")
        return 0


def llm_status():
    model = os.getenv("LLM_MODEL")
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    return {"configured": bool(model and key), "model": model}


def health():
    count = count_documents()
    llm = llm_status()
    return {
        "status": "ok" if count > 0 and llm["configured"] else "degraded",
        "knowledgeBase": {"ready": count > 0, "documentCount": count},
        "llm": llm,
    }


def check_ready():
    if count_documents() == 0:
        raise ServiceError(
            503,
            "KNOWLEDGE_BASE_NOT_READY",
            "Build it first: python app/ingestion/build_database.py",
        )
    if not llm_status()["configured"]:
        raise ServiceError(503, "LLM_NOT_CONFIGURED", "Set LLM_MODEL and GOOGLE_API_KEY")


def run_pipeline(step):
    try:
        return step()
    except ValueError as error:  # includes invalid JSON
        logger.exception("Unreadable model reply")
        raise ServiceError(502, "LLM_INVALID_RESPONSE", "The model reply could not be read") from error
    except RuntimeError as error:
        logger.exception("Analysis failed")
        raise ServiceError(502, "LLM_REQUEST_FAILED", "The model request failed") from error
    except Exception as error:
        logger.exception("RAG pipeline failed")
        raise ServiceError(503, "RAG_PIPELINE_UNAVAILABLE", "See the service log") from error


def ask(question):
    check_ready()

    def step():
        from ask_rag import ask_rag

        answer, sources = ask_rag(question)
        if not answer:
            raise RuntimeError("The LLM call failed")
        return {"answer": answer, "sources": sources}

    return run_pipeline(step)


def to_finding(item):
    """Turns one item from audit_contract() into the shape of normalizeFindings.js."""
    if not isinstance(item, dict) or not item.get("vulnerability") or not item.get("explanation"):
        raise ValueError("Unexpected finding: " + repr(item))

    severity = str(item.get("severity", "")).strip().lower()
    function = item.get("function")

    return {
        "source": "genai",
        "type": str(item["vulnerability"]),
        "severity": severity if severity in ("high", "medium", "low") else "unknown",
        "confidence": None,
        "description": str(item["explanation"]),
        "locations": [{"function": str(function), "code": None, "line": None}] if function else [],
        "fix": str(item.get("fix") or ""),
    }


def audit(filename, source_code):
    check_ready()

    def step():
        from audit import audit_contract

        return [to_finding(item) for item in audit_contract(source_code)]

    return {"contract": {"filename": filename}, "findings": run_pipeline(step)}
