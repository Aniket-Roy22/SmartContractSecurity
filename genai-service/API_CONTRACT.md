# GenAI service API contract

The Express server does not call this service yet. This note describes what it can expect.

## Running

Use Python 3.11 or 3.12. From `genai-service/`:

```sh
pip install -r requirements.txt
python app/ingestion/build_database.py   # once; needs internet for the SWC pages
uvicorn app.api.main:app --port 8000
```

The ingestion script reads `knowledge_base/` relative to the current folder, so run it from
`genai-service/`. The API itself can be started from anywhere with `--app-dir <path to genai-service>`.

Create `genai-service/.env`:

```sh
GOOGLE_API_KEY=your-key
LLM_MODEL=a-gemini-model-name
```

Interactive docs are at `http://localhost:8000/docs`.

## `GET /health`

Always 200. Does not call the model and does not create the knowledge base.

```json
{
  "status": "ok",
  "knowledgeBase": { "ready": true, "documentCount": 1234 },
  "llm": { "configured": true, "model": "a-gemini-model-name" }
}
```

`status` is `degraded` if the knowledge base is empty or `LLM_MODEL` or the key is missing.
`configured` means the values are set, not that the key works.

## `POST /api/rag/ask`

Request: `{ "question": "What is reentrancy?" }` (not blank, at most 2000 characters)

Response: `{ "answer": "...", "sources": ["SWC-107.pdf"] }`

## `POST /api/audit`

Request (JSON, not a file upload):

```json
{ "filename": "Vulnerable.sol", "sourceCode": "pragma solidity ^0.8.0; ..." }
```

`filename` must end in `.sol`. `sourceCode` must not be blank, at most 1,048,576 characters.

Response:

```json
{
  "contract": { "filename": "Vulnerable.sol" },
  "findings": [
    {
      "source": "genai",
      "type": "Reentrancy",
      "severity": "high",
      "confidence": null,
      "description": "The balance is set to zero after the external call.",
      "locations": [{ "function": "withdraw", "code": null, "line": null }],
      "fix": "Set the balance to zero before the call."
    }
  ]
}
```

`findings` is `[]` when the model reports no problem. That does not prove the contract is safe.

## Findings schema

Each item matches `server/src/utils/normalizeFindings.js`, with one extra field, `fix`.

| Field | Type | Value |
|---|---|---|
| `source` | string | Always `"genai"` (the others are `"slither"` and `"mythril"`) |
| `type` | string | Vulnerability name written by the model. Free text, not a detector id or SWC id |
| `severity` | string | `high`, `medium`, `low` or `unknown` |
| `confidence` | null | Always `null`, as for Mythril |
| `description` | string | The model's explanation |
| `locations` | array | Zero or one item. Empty if the model named no function |
| `locations[].function` | string | Function name written by the model |
| `locations[].code` | null | Always `null` |
| `locations[].line` | null | Always `null`; the model is not asked for line numbers |
| `fix` | string | Remediation advice, at the top level of the finding (not inside `locations`). May be `""` |

`locations` follows the Mythril shape (`function`, `code`, `line`). Slither locations use
`name`, `type` and `sourceMapping`, so a consumer must handle both, and should treat `fix`
as optional because Slither and Mythril findings do not have it.

## Errors

Invalid input gives 422 in FastAPI's standard shape: `{ "detail": [ ... ] }`.

Other errors are `{ "message": "CODE", "detail": "text" }`:

| Status | `message` | Meaning |
|---|---|---|
| 502 | `LLM_REQUEST_FAILED` | The model call failed |
| 502 | `LLM_INVALID_RESPONSE` | The model reply was not a usable list of findings |
| 503 | `KNOWLEDGE_BASE_NOT_READY` | `chroma_db/` is missing or empty |
| 503 | `LLM_NOT_CONFIGURED` | `LLM_MODEL` or the API key is not set |
| 503 | `RAG_PIPELINE_UNAVAILABLE` | Retrieval or loading failed; see the service log |
