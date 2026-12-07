"""Down provider: behaves like a model that never answers (for fallback tests)."""

import time

DOWN_DELAY_SECONDS = 0.1


# Wait briefly, then fail like a timeout.
def call(prompt_name: str, variables: dict) -> dict:
    """Always raise TimeoutError."""
    time.sleep(DOWN_DELAY_SECONDS)
    raise TimeoutError("LLM provider is down")
