"""Anthropic provider tests with a stub client: no network, no key."""

from types import SimpleNamespace

import anthropic
import httpx
import pytest
from pydantic import BaseModel

from app.ai_gateway.prompts import Prompt
from app.ai_gateway.providers import anthropic_provider


class Answer(BaseModel):
    """Toy output schema."""

    value: int


PROMPT = Prompt(name="t/x", version=1, tier="small", system="sys", user="usr")


# A stub client whose messages.parse returns a canned response or raises.
def make_client(response=None, error=None):
    calls = []

    def parse(**kwargs):
        calls.append(kwargs)
        if error:
            raise error
        return response

    return SimpleNamespace(messages=SimpleNamespace(parse=parse)), calls


def reply(parsed, stop_reason="end_turn"):
    usage = SimpleNamespace(input_tokens=100, output_tokens=20)
    return SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason, usage=usage)


# Request shape: pinned model, token cap, schema, low effort and no sampling parameters.
def test_request_has_model_schema_low_effort_and_no_temperature():
    client, calls = make_client(reply(Answer(value=3)))
    result = anthropic_provider.call(PROMPT, Answer, "claude-haiku-5-5", 400, client)
    sent = calls[0]
    assert sent["model"] == "claude-haiku-5-5" and sent["max_tokens"] == 400
    assert sent["output_format"] is Answer and sent["system"] == "sys"
    assert sent["output_config"] == {"effort": "low"}
    assert "temperature" not in sent and "top_p" not in sent
    assert result.output == {"value": 3}
    assert (result.input_tokens, result.output_tokens) == (100, 20)


# A refusal or missing parsed output comes back empty so validation fails and retry runs.
def test_refusal_and_missing_output_are_invalid():
    for response in (reply(None, "refusal"), reply(None)):
        client, _ = make_client(response)
        assert anthropic_provider.call(PROMPT, Answer, "m", 400, client).output == {}


# A retry appends the validation error to the user message.
def test_validation_error_is_appended_to_the_user_message():
    client, calls = make_client(reply(Answer(value=1)))
    anthropic_provider.call(PROMPT, Answer, "m", 400, client, validation_error="value missing")
    assert "value missing" in calls[0]["messages"][0]["content"]


# SDK timeouts become TimeoutError; other SDK errors become ProviderError.
def test_sdk_errors_are_mapped():
    request = httpx.Request("POST", "https://api.example.invalid")
    client, _ = make_client(error=anthropic.APITimeoutError(request=request))
    with pytest.raises(TimeoutError):
        anthropic_provider.call(PROMPT, Answer, "m", 400, client)
    client, _ = make_client(error=anthropic.APIConnectionError(request=request))
    with pytest.raises(anthropic_provider.ProviderError):
        anthropic_provider.call(PROMPT, Answer, "m", 400, client)
