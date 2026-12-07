"""Fake provider: calls the handler a feature module registered for the prompt name."""

from collections.abc import Callable

FAKE_HANDLERS: dict[str, Callable[[dict], dict]] = {}


# Feature modules call this to register their deterministic fake answer.
def register(prompt_name: str, handler: Callable[[dict], dict]) -> None:
    """Remember the handler for prompt_name."""
    FAKE_HANDLERS[prompt_name] = handler


# No handler means an empty object, which fails validation and proves the fallback.
def call(prompt_name: str, variables: dict) -> dict:
    """Return the fake model output for this prompt."""
    handler = FAKE_HANDLERS.get(prompt_name)
    return handler(variables) if handler else {}
