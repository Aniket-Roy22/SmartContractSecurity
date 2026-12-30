from fastapi import APIRouter

from api import service
from api.schemas import AuditRequest, AuditResponse, HealthResponse, RagRequest, RagResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health():
    return service.health()


@router.post("/api/rag/ask", response_model=RagResponse)
def ask(request: RagRequest):
    return service.ask(request.question)


@router.post("/api/audit", response_model=AuditResponse)
def audit(request: AuditRequest):
    return service.audit(request.filename, request.sourceCode)
