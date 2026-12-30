from typing import Literal

from pydantic import BaseModel, Field, field_validator

# same limit as the Express upload (server/src/config/multerConfig.js)
MAX_SOURCE_LENGTH = 1024 * 1024


def not_blank(value):
    if not value.strip():
        raise ValueError("must not be blank")
    return value


class RagRequest(BaseModel):
    question: str = Field(max_length=2000)

    _check_question = field_validator("question")(not_blank)


class RagResponse(BaseModel):
    answer: str
    sources: list[str]


class AuditRequest(BaseModel):
    filename: str = Field(max_length=255)
    sourceCode: str = Field(max_length=MAX_SOURCE_LENGTH)

    _check_source = field_validator("sourceCode")(not_blank)

    @field_validator("filename")
    @classmethod
    def check_extension(cls, value):
        if not value.lower().endswith(".sol"):
            raise ValueError("must be a .sol file")
        return value


class Location(BaseModel):
    function: str
    code: str | None = None
    line: int | None = None


class Finding(BaseModel):
    source: Literal["genai"] = "genai"
    type: str
    severity: Literal["high", "medium", "low", "unknown"]
    confidence: None = None
    description: str
    locations: list[Location]
    fix: str


class Contract(BaseModel):
    filename: str


class AuditResponse(BaseModel):
    contract: Contract
    findings: list[Finding]


class KnowledgeBaseStatus(BaseModel):
    ready: bool
    documentCount: int


class LlmStatus(BaseModel):
    configured: bool
    model: str | None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    knowledgeBase: KnowledgeBaseStatus
    llm: LlmStatus
