"""API tests with the model and the knowledge base faked, so no API key is needed.

Run from anywhere: python -m pytest genai-service/tests/test_api.py
"""

import sys
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import config
from api import service
from api.main import app

client = TestClient(app)

CONTRACT = {"filename": "Vulnerable.sol", "sourceCode": "contract Vulnerable {}"}


def fake_module(monkeypatch, name, **functions):
    module = types.ModuleType(name)
    module.__dict__.update(functions)
    monkeypatch.setitem(sys.modules, name, module)


@pytest.fixture
def ready(monkeypatch):
    monkeypatch.setattr(service, "count_documents", lambda: 10)
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")


def test_paths_are_inside_genai_service():
    service_dir = Path(__file__).resolve().parents[1]
    assert config.CHROMA_DIR == service_dir / "chroma_db"


def test_health_does_not_create_a_store(monkeypatch, tmp_path):
    store = tmp_path / "chroma_db"
    monkeypatch.setattr(service, "CHROMA_DIR", store)

    body = client.get("/health").json()

    assert body["status"] == "degraded"
    assert body["knowledgeBase"] == {"ready": False, "documentCount": 0}
    assert not store.exists()


def test_health_does_not_create_a_collection(monkeypatch, tmp_path):
    chromadb = pytest.importorskip("chromadb")
    existing = chromadb.PersistentClient(path=str(tmp_path))
    monkeypatch.setattr(service, "CHROMA_DIR", tmp_path)

    assert client.get("/health").json()["knowledgeBase"]["documentCount"] == 0
    assert existing.list_collections() == []


def test_health_counts_documents(monkeypatch, tmp_path):
    chromadb = pytest.importorskip("chromadb")
    collection = chromadb.PersistentClient(path=str(tmp_path)).create_collection(
        config.COLLECTION_NAME, embedding_function=None
    )
    collection.add(ids=["1"], documents=["note"], embeddings=[[0.1, 0.2]])
    monkeypatch.setattr(service, "CHROMA_DIR", tmp_path)

    assert client.get("/health").json()["knowledgeBase"] == {"ready": True, "documentCount": 1}


def test_audit_returns_findings_in_backend_shape(monkeypatch, ready):
    item = {
        "vulnerability": "Reentrancy",
        "severity": "High",
        "function": "withdraw",
        "explanation": "State is updated after the call.",
        "fix": "Update the balance first.",
    }
    fake_module(monkeypatch, "audit", audit_contract=lambda code: [item])

    response = client.post("/api/audit", json=CONTRACT)

    assert response.status_code == 200
    assert response.json() == {
        "contract": {"filename": "Vulnerable.sol"},
        "findings": [
            {
                "source": "genai",
                "type": "Reentrancy",
                "severity": "high",
                "confidence": None,
                "description": "State is updated after the call.",
                "locations": [{"function": "withdraw", "code": None, "line": None}],
                "fix": "Update the balance first.",
            }
        ],
    }


def test_rag_returns_answer_and_sources(monkeypatch, ready):
    fake_module(monkeypatch, "ask_rag", ask_rag=lambda question: ("An answer", ["SWC-107.pdf"]))

    response = client.post("/api/rag/ask", json={"question": "What is reentrancy?"})

    assert response.json() == {"answer": "An answer", "sources": ["SWC-107.pdf"]}


def test_failed_llm_call_is_502(monkeypatch, ready):
    fake_module(monkeypatch, "ask_rag", ask_rag=lambda question: (None, []))

    response = client.post("/api/rag/ask", json={"question": "What is reentrancy?"})

    assert response.status_code == 502
    assert response.json()["message"] == "LLM_REQUEST_FAILED"


@pytest.mark.parametrize("result", [["not a dict"], [{"severity": "High"}]])
def test_unreadable_findings_are_502(monkeypatch, ready, result):
    fake_module(monkeypatch, "audit", audit_contract=lambda code: result)

    response = client.post("/api/audit", json=CONTRACT)

    assert response.status_code == 502
    assert response.json()["message"] == "LLM_INVALID_RESPONSE"


def test_missing_knowledge_base_is_503(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "CHROMA_DIR", tmp_path / "chroma_db")

    response = client.post("/api/audit", json=CONTRACT)

    assert response.status_code == 503
    assert response.json()["message"] == "KNOWLEDGE_BASE_NOT_READY"


@pytest.mark.parametrize(
    "body",
    [
        {"filename": "a.txt", "sourceCode": "contract A {}"},
        {"filename": "a.sol", "sourceCode": "   "},
        {"filename": "a.sol"},
    ],
)
def test_bad_input_is_422(body):
    assert client.post("/api/audit", json=body).status_code == 422


def test_audit_contract_raises_when_the_llm_fails(monkeypatch):
    database = types.SimpleNamespace(similarity_search=lambda topic, k: [])
    fake_module(monkeypatch, "ask_rag", database=database)
    fake_module(monkeypatch, "llm", ask_llm=lambda prompt: None)
    monkeypatch.delitem(sys.modules, "audit", raising=False)

    import audit

    with pytest.raises(RuntimeError):
        audit.audit_contract("contract A {}")
    sys.modules.pop("audit", None)
