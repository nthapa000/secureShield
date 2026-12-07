"""The AI gateway interface every AI feature uses (MAIN_PLAN 12a.2).

Phase 0: fake and down providers, kill switch, length cap, masking. The rate limits,
budgets and the anthropic provider arrive in task A9.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.ai_gateway import guards, prompts
from app.ai_gateway.models import AiInteraction, AiSwitch
from app.ai_gateway.providers import down, fake
from app.config import get_settings
from app.shared.errors import AppError
from app.shared.masking import mask_pii

T = TypeVar("T", bound=BaseModel)


class AiUnavailable(Exception):
    """The model cannot answer; the feature must use its fallback."""

    def __init__(
        self, reason: Literal["kill_switch", "timeout", "provider_error", "invalid_output"]
    ):
        super().__init__(reason)
        self.reason = reason


class InputTooLong(AppError):
    """413 INPUT_TOO_LONG."""

    def __init__(self, max_chars: int):
        super().__init__(
            "INPUT_TOO_LONG", f"Please keep your message under {max_chars} characters.", 413
        )


class RateLimited(AppError):
    """429 RATE_LIMITED or AI_BUDGET_EXCEEDED."""


@dataclass
class AiTrace:
    """One per user AI request; filled while the request runs, saved by finish_trace."""

    module: str
    user_id: UUID
    input_masked: str
    started: float
    guard_hits: list[str] = field(default_factory=list)
    prompt_versions: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: Decimal = Decimal("0")


# True when the module's kill switch is on (a missing row counts as on).
def is_enabled(session: Session, module: str) -> bool:
    """Read the kill switch for an AI module."""
    switch = session.get(AiSwitch, module)
    return switch is None or switch.enabled


# Input guards: length cap, masking, injection score, kill switch.
def start_trace(
    session: Session, module: str, user_id: UUID, raw_input: str, max_chars: int
) -> AiTrace:
    """Check the request and open a trace; raises InputTooLong or AiUnavailable."""
    if not guards.check_length(raw_input, max_chars):
        raise InputTooLong(max_chars)
    masked = mask_pii(raw_input)
    hits = guards.injection_score(raw_input)
    if masked != raw_input:
        hits.append("IN-3")
    trace = AiTrace(module, user_id, masked, time.monotonic(), guard_hits=hits)
    if not is_enabled(session, module):
        raise AiUnavailable("kill_switch")
    return trace


# Call the provider once; map failures to AiUnavailable.
def call_provider(prompt_name: str, variables: dict) -> dict:
    """Run the configured provider and return its raw dict."""
    provider = get_settings().llm_provider
    try:
        if provider == "fake":
            return fake.call(prompt_name, variables)
        if provider == "down":
            return down.call(prompt_name, variables)
    except TimeoutError:
        raise AiUnavailable("timeout") from None
    raise AiUnavailable("provider_error")


# Render the prompt, call the model, validate; one retry on invalid output.
def complete(
    trace: AiTrace,
    prompt_name: str,
    variables: dict,
    output_model: type[T],
    tier: Literal["small", "mid"],
) -> T:
    """Return a validated output_model instance or raise AiUnavailable."""
    prompt = prompts.load_prompt(prompt_name, variables)
    trace.prompt_versions.append(f"{prompt.name}.v{prompt.version}")
    trace.models.append(f"{tier}:{get_settings().llm_provider}")
    for _attempt in range(2):
        raw = call_provider(prompt_name, variables)
        try:
            return output_model.model_validate(raw)
        except ValidationError:
            variables = {**variables, "validation_error": "Return only valid JSON for the schema."}
    raise AiUnavailable("invalid_output")


# Save one ai_interactions row for the request.
def finish_trace(
    session: Session,
    trace: AiTrace,
    *,
    output: dict,
    outcome: str,
    sources: list | None = None,
    confidence: str | None = None,
) -> None:
    """Write the trace to ai_interactions."""
    session.add(
        AiInteraction(
            user_id=trace.user_id,
            module=trace.module,
            input_masked=trace.input_masked,
            output=output,
            sources=sources,
            confidence=confidence,
            outcome=outcome,
            guard_hits=trace.guard_hits,
            prompt_versions=trace.prompt_versions,
            models=trace.models,
            input_tokens=trace.input_tokens,
            output_tokens=trace.output_tokens,
            cost_usd=trace.cost_usd,
            latency_ms=int((time.monotonic() - trace.started) * 1000),
        )
    )


# Feature modules register their fake handler here.
def register_fake(prompt_name: str, handler: Callable[[dict], dict]) -> None:
    """Register a deterministic fake answer for a prompt name."""
    fake.register(prompt_name, handler)
