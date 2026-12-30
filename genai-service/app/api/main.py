import sys
from pathlib import Path

# the existing modules use imports like "from llm import ask_llm", so app/ must be on the path
APP_DIR = str(Path(__file__).resolve().parents[1])
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from config import ENV_FILE
from api.routes import router
from api.service import ServiceError

load_dotenv(ENV_FILE)

app = FastAPI(title="Smart Contract GenAI Service")
app.include_router(router)


@app.exception_handler(ServiceError)
def handle_service_error(request, error):
    return JSONResponse(
        status_code=error.status_code,
        content={"message": error.code, "detail": error.detail},
    )
