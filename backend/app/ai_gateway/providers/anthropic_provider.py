"""Real model provider (the only file that imports anthropic)."""

from dataclasses import dataclass

import anthropic
from pydantic import BaseModel, ValidationError

from app.ai_gateway.prompts import Prompt


class ProviderError(Exception):
    """The model service failed in a way that is not a timeout."""


@dataclass
class ProviderResult:
    """Raw output dict plus the token usage reported by the model service."""

    output: dict
    input_tokens: int
    output_tokens: int


# Build the SDK client with the timeout from config and no SDK retries (gateway retries itself).
def make_client(api_key: str, timeout_seconds: float) -> anthropic.Anthropic:
    """Return a configured Anthropic client."""
    return anthropic.Anthropic(api_key=api_key, timeout=timeout_seconds, max_retries=0)


# One structured call; refusal or unparsable output returns {} so the gateway retries or falls back.
def call(
    prompt: Prompt,
    output_model: type[BaseModel],
    model: str,
    max_tokens: int,
    client,
    validation_error: str | None = None,
) -> ProviderResult:
    """Call messages.parse and return the parsed output with usage."""
    user = prompt.user
    if validation_error:
        user += f"\n\nYour previous answer was invalid: {validation_error}\nReturn valid JSON only."
    try:
        response = client.messages.parse(
            model=model,
            max_tokens=max_tokens,
            system=prompt.system,
            messages=[{"role": "user", "content": user}],
            output_format=output_model,
            output_config={"effort": "low"},
        )
    except anthropic.APITimeoutError:
        raise TimeoutError("model timed out") from None
    except ValidationError:
        return ProviderResult({}, 0, 0)
    except anthropic.APIError as error:
        raise ProviderError(type(error).__name__) from None
    usage = response.usage
    parsed = response.parsed_output
    refused = response.stop_reason == "refusal" or parsed is None
    output = {} if refused else parsed.model_dump()
    return ProviderResult(output, usage.input_tokens, usage.output_tokens)
