"""OpenAI-compatible provider (OpenAI and Groq): one chat-completions call over plain httpx."""

import json

import httpx
from pydantic import BaseModel, ValidationError

from app.ai_gateway.prompts import Prompt
from app.ai_gateway.providers.anthropic_provider import ProviderError, ProviderResult

BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
}


# HTTP client with the key and the timeout from config; transport is only for tests.
def make_client(
    base_url: str,
    api_key: str,
    timeout_seconds: float,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Client:
    """Return a client that talks to base_url with a bearer key."""
    return httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=timeout_seconds,
        transport=transport,
    )


# Parse the reply content into the output model; anything invalid returns {} (gateway retries).
def parse_content(content: str | None, output_model: type[BaseModel]) -> dict:
    """Return the validated output as a dict, or an empty dict."""
    if not content:
        return {}
    try:
        return output_model.model_validate(json.loads(content)).model_dump()
    except (ValueError, ValidationError):
        return {}


# One JSON-mode call; no temperature or other sampling parameters are sent.
def call(
    prompt: Prompt,
    output_model: type[BaseModel],
    model: str,
    max_tokens: int,
    client: httpx.Client,
    validation_error: str | None = None,
) -> ProviderResult:
    """Call /chat/completions and return the parsed output with token usage."""
    system = (
        f"{prompt.system}\n\nReturn only JSON for this schema: {output_model.model_json_schema()}"
    )
    user = prompt.user
    if validation_error:
        user += f"\n\nYour previous answer was invalid: {validation_error}\nReturn valid JSON only."
    body = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
    }
    try:
        response = client.post("/chat/completions", json=body)
        response.raise_for_status()
    except httpx.TimeoutException:
        raise TimeoutError("model timed out") from None
    except httpx.HTTPError as error:
        raise ProviderError(type(error).__name__) from None
    data = response.json()
    choices = data.get("choices") or [{}]
    content = (choices[0].get("message") or {}).get("content")
    usage = data.get("usage") or {}
    return ProviderResult(
        parse_content(content, output_model),
        usage.get("prompt_tokens", 0),
        usage.get("completion_tokens", 0),
    )
