"""OpenAI-compatible provider tests (OpenAI and Groq) with a mock transport: no network, no key."""

import json

import httpx
import pytest
from pydantic import BaseModel

from app.ai_gateway.prompts import Prompt
from app.ai_gateway.providers import anthropic_provider, openai_compatible_provider

BASE_URL = "https://api.example.test/v1"


class Answer(BaseModel):
    """Toy output schema."""

    value: int


PROMPT = Prompt(name="t/x", version=1, tier="small", system="sys", user="usr")


# A client whose transport returns a canned chat-completions reply (or raises) and records requests.
def make_client(content=None, status=200, error=None):
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if error:
            raise error
        body = {
            "choices": [{"message": {"content": content}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20},
        }
        return httpx.Response(status, json=body)

    client = openai_compatible_provider.make_client(
        BASE_URL, "secret-key", 8.0, transport=httpx.MockTransport(handler)
    )
    return client, requests


# Valid JSON becomes the output dict and token usage is read from the reply.
def test_valid_json_returns_output_and_usage():
    client, requests = make_client('{"value": 3}')
    result = openai_compatible_provider.call(PROMPT, Answer, "gpt-x", 400, client)
    assert result.output == {"value": 3}
    assert (result.input_tokens, result.output_tokens) == (100, 20)
    request = requests[0]
    body = json.loads(request.content)
    assert str(request.url) == f"{BASE_URL}/chat/completions"
    assert request.headers["authorization"] == "Bearer secret-key"
    assert body["model"] == "gpt-x"
    assert body["response_format"] == {"type": "json_object"}
    assert "temperature" not in body


# Invalid or empty model output returns {} so the gateway retries or falls back.
@pytest.mark.parametrize("content", ["not json", '{"value": "abc"}', None, ""])
def test_invalid_output_returns_empty_dict(content):
    client, _ = make_client(content)
    assert openai_compatible_provider.call(PROMPT, Answer, "m", 400, client).output == {}


# A validation error is appended to the user message for the retry.
def test_validation_error_is_added_to_the_user_message():
    client, requests = make_client('{"value": 1}')
    openai_compatible_provider.call(
        PROMPT, Answer, "m", 400, client, validation_error="value missing"
    )
    messages = json.loads(requests[0].content)["messages"]
    assert "value missing" in messages[-1]["content"]


# Timeouts become TimeoutError; HTTP errors and connection errors become ProviderError.
def test_timeout_and_http_errors_are_mapped():
    request = httpx.Request("POST", BASE_URL)
    client, _ = make_client(error=httpx.ReadTimeout("slow", request=request))
    with pytest.raises(TimeoutError):
        openai_compatible_provider.call(PROMPT, Answer, "m", 400, client)
    for status in (401, 500):
        client, _ = make_client("{}", status=status)
        with pytest.raises(anthropic_provider.ProviderError):
            openai_compatible_provider.call(PROMPT, Answer, "m", 400, client)
    client, _ = make_client(error=httpx.ConnectError("down", request=request))
    with pytest.raises(anthropic_provider.ProviderError):
        openai_compatible_provider.call(PROMPT, Answer, "m", 400, client)
