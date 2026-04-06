"""OpenRouter LLM client with structured output support.

Architecture:
- Uses the openai SDK pointed at OpenRouter's endpoint.
- Exposes `invoke_structured()` which returns a parsed Pydantic model.
- Falls back to manual JSON parsing if structured output fails.
- Includes a demo/mock mode when no API key is present.
"""

import json
import logging
import os
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

# Default model -- can be changed in one place.
DEFAULT_MODEL = "qwen/qwen3.6-plus:free"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class LLMClient:
    """Wrapper around OpenRouter via the openai SDK."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
    ) -> None:
        self._api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "")
        self._model = model
        self._client: OpenAI | None = None
        self._demo_mode = False

        if not self._api_key:
            logger.warning("No OPENROUTER_API_KEY -- running in demo/mock mode.")
            self._demo_mode = True
        else:
            self._client = OpenAI(
                api_key=self._api_key,
                base_url=OPENROUTER_BASE_URL,
                default_headers={
                    "HTTP-Referer": "https://psytoolkit-assistant.local",
                    "X-Title": "PsyToolkit Assistant",
                },
            )

    # -- public API --------------------------------------------------------

    @property
    def is_demo(self) -> bool:
        return self._demo_mode

    @property
    def model_name(self) -> str:
        return self._model

    def invoke_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        output_cls: type[T],
    ) -> T:
        """Send a request and parse the response into *output_cls*.

        Uses OpenRouter's JSON Schema response_format for structured output.
        If parsing fails, retries with an explicit schema prompt.  If that
        also fails, returns a minimally-populated instance with the error.
        """
        if self._demo_mode:
            return self._mock_response(output_cls, user_prompt)

        assert self._client is not None

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        # Attempt 1: structured output via response_format
        try:
            schema = output_cls.model_json_schema()
            response = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=0.2,
                max_tokens=4096,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": output_cls.__name__,
                        "strict": True,
                        "schema": schema,
                    },
                },
            )
            text = response.choices[0].message.content or ""
            return output_cls.model_validate_json(text)
        except Exception as first_err:
            logger.warning("Structured output attempt 1 failed: %s", first_err)

        # Attempt 2: ask for raw JSON with schema in the prompt
        try:
            schema_json = json.dumps(output_cls.model_json_schema(), indent=2)
            retry_system = (
                f"{system_prompt}\n\n"
                f"IMPORTANT: respond ONLY with valid JSON matching this schema:\n"
                f"{schema_json}\n\n"
                f"Do not include any text outside the JSON object."
            )
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": retry_system},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=4096,
            )
            text = (response.choices[0].message.content or "").strip()
            # Strip markdown fences if present.
            if text.startswith("```"):
                text = text.split("\n", 1)[-1]
                if text.endswith("```"):
                    text = text[:-3]
            return output_cls.model_validate_json(text)
        except Exception as second_err:
            logger.error("Structured output attempt 2 failed: %s", second_err)
            return self._fallback(output_cls, str(second_err))

    # -- internals ---------------------------------------------------------

    @staticmethod
    def _fallback(output_cls: type[T], error_msg: str) -> T:
        """Return a minimally-valid instance when parsing totally fails."""
        data: dict = {}
        for name, info in output_cls.model_fields.items():
            if name == "summary":
                data[name] = f"[Parse error] The model returned an unparseable response. Error: {error_msg}"
            elif info.annotation is bool:
                data[name] = False
            elif info.annotation is str:
                data[name] = ""
            elif hasattr(info.annotation, "__origin__") and info.annotation.__origin__ is list:
                data[name] = []
            else:
                data[name] = ""
        return output_cls.model_validate(data)

    @staticmethod
    def _mock_response(output_cls: type[T], user_prompt: str) -> T:
        """Generate a plausible mock response for demo mode."""
        snippet = user_prompt[:120]
        data: dict = {}
        for name, info in output_cls.model_fields.items():
            if name == "summary":
                data[name] = f"[DEMO MODE] Mock response for: {snippet}..."
            elif name in ("script", "fixed_script", "minimally_corrected_script"):
                data[name] = (
                    "# -- DEMO MODE: no real model call --\n"
                    "# This is a placeholder script.\n"
                    "options\n"
                    "  resolution 800 600\n\n"
                    "task DemoTask\n"
                    "  keys a l\n"
                    '  show text "demo"\n'
                    "  readkey 1 3000\n"
                    "  save RT STATUS\n\n"
                    "block DemoBlock\n"
                    "  tasklist\n"
                    "    DemoTask 5\n"
                    "  end\n"
                )
            elif name == "task_type":
                data[name] = "demo"
            elif name == "valid_likely":
                data[name] = True
            elif hasattr(info.annotation, "__origin__") and info.annotation.__origin__ is list:
                data[name] = ["[DEMO] No API key -- set OPENROUTER_API_KEY to get real results."]
            else:
                data[name] = ""
        return output_cls.model_validate(data)
