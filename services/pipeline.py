"""Task pipelines: generate, fix, debug, explain, validate.

Each function retrieves relevant reference chunks, builds the prompt, calls
the LLM with the appropriate structured-output schema, and returns the typed
result.
"""

import logging
from typing import TypeVar

from pydantic import BaseModel

from llm.client import LLMClient
from retrieval.search import ReferenceIndex
from schemas.results import (
    GenerateScriptResult,
    FixScriptResult,
    DebugScriptResult,
    ExplainScriptResult,
    ValidateScriptResult,
)
from .prompts import (
    SYSTEM_BASE,
    GENERATE_USER,
    FIX_USER,
    DEBUG_USER,
    EXPLAIN_USER,
    VALIDATE_USER,
)

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

# Maximum chars of reference context injected into the system prompt.
_MAX_CONTEXT_CHARS = 8000


def _build_context(index: ReferenceIndex, query: str, top_k: int = 6) -> str:
    """Retrieve and format the most relevant reference chunks."""
    results = index.search(query, top_k=top_k)
    if not results:
        return "(No reference material loaded.)"

    parts: list[str] = []
    total = 0
    for chunk, score in results:
        snippet = chunk.text
        if total + len(snippet) > _MAX_CONTEXT_CHARS:
            remaining = _MAX_CONTEXT_CHARS - total
            if remaining > 200:
                snippet = snippet[:remaining] + "..."
            else:
                break
        parts.append(f"[{chunk.label}] (relevance: {score:.2f})\n{snippet}")
        total += len(snippet)

    return "\n\n".join(parts)


def _run(
    client: LLMClient,
    index: ReferenceIndex,
    instruction: str,
    script: str,
    user_template: str,
    output_cls: type[T],
) -> T:
    """Generic pipeline: retrieve -> prompt -> structured LLM call."""
    # Build retrieval query from both the instruction and the script.
    query_parts = [instruction]
    if script.strip():
        # Include first ~500 chars of the script for better retrieval.
        query_parts.append(script[:500])
    query = " ".join(query_parts)

    context = _build_context(index, query)
    system_prompt = SYSTEM_BASE.format(context=context)
    user_prompt = user_template.format(instruction=instruction, script=script)

    return client.invoke_structured(system_prompt, user_prompt, output_cls)


# ---- Public pipeline functions ----

def generate(client: LLMClient, index: ReferenceIndex, instruction: str, script: str = "") -> GenerateScriptResult:
    return _run(client, index, instruction, script, GENERATE_USER, GenerateScriptResult)


def fix(client: LLMClient, index: ReferenceIndex, instruction: str, script: str) -> FixScriptResult:
    return _run(client, index, instruction, script, FIX_USER, FixScriptResult)


def debug(client: LLMClient, index: ReferenceIndex, instruction: str, script: str) -> DebugScriptResult:
    return _run(client, index, instruction, script, DEBUG_USER, DebugScriptResult)


def explain(client: LLMClient, index: ReferenceIndex, instruction: str, script: str) -> ExplainScriptResult:
    return _run(client, index, instruction, script, EXPLAIN_USER, ExplainScriptResult)


def validate(client: LLMClient, index: ReferenceIndex, instruction: str, script: str) -> ValidateScriptResult:
    return _run(client, index, instruction, script, VALIDATE_USER, ValidateScriptResult)
