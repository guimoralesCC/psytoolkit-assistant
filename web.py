"""PsyToolkit Assistant -- FastAPI web server.

Replaces the Tkinter GUI with a web interface while reusing the same
LLM client, retrieval index, and pipeline logic.
"""

import logging
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from llm.client import LLMClient
from retrieval.loader import load_reference_folder
from retrieval.search import ReferenceIndex
from services import pipeline

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
except ImportError:
    pass

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)-28s  %(levelname)-7s  %(message)s",
)
logger = logging.getLogger(__name__)

api_key = os.environ.get("OPENROUTER_API_KEY", "")
model = os.environ.get("PSYTOOLKIT_MODEL", "")

client = LLMClient(api_key=api_key, model=model or "qwen/qwen3.6-plus:free")
index = ReferenceIndex()

# Auto-load reference folder if present.
ref_path = os.path.join(os.path.dirname(__file__), "reference")
if os.path.isdir(ref_path):
    chunks = load_reference_folder(ref_path)
    if chunks:
        index.build(chunks)
        logger.info("Loaded %d reference chunks from %s", len(chunks), ref_path)

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(title="PsyToolkit Assistant")
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")


class ActionRequest(BaseModel):
    instruction: str = ""
    script: str = ""


@app.get("/", response_class=HTMLResponse)
async def root():
    with open(os.path.join(os.path.dirname(__file__), "static", "index.html")) as f:
        return f.read()


@app.get("/api/status")
async def status():
    return {
        "mode": "DEMO" if client.is_demo else "CONNECTED",
        "model": client.model_name,
        "refs_loaded": index.is_loaded,
        "ref_chunks": index.chunk_count,
    }


def _run_action(action_fn, req: ActionRequest):
    try:
        result = action_fn(client, index, req.instruction or "(no instruction)", req.script)
        return JSONResponse(content=result.model_dump())
    except Exception as e:
        logger.exception("Action failed")
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.post("/api/generate")
async def api_generate(req: ActionRequest):
    return _run_action(pipeline.generate, req)


@app.post("/api/fix")
async def api_fix(req: ActionRequest):
    return _run_action(pipeline.fix, req)


@app.post("/api/debug")
async def api_debug(req: ActionRequest):
    return _run_action(pipeline.debug, req)


@app.post("/api/explain")
async def api_explain(req: ActionRequest):
    return _run_action(pipeline.explain, req)


@app.post("/api/validate")
async def api_validate(req: ActionRequest):
    return _run_action(pipeline.validate, req)
