"""The AI gateway interface every AI feature uses (MAIN_PLAN 12a.2).

Providers: fake (default), down (always times out) and anthropic (real). Guards: length cap,
masking, injection score, kill switch, rate limit, token and USD budgets, canary check.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.ai_gateway import guards, prompts, rules, service
from app.ai_gateway.models import AiInteraction, AiSwitch
from app.ai_gateway.providers import anthropic_provider, down, fake, openai_compatible_provider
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
    check_limits(session, user_id)
    return trace


# RATE-1 and BUDGET-1: per-user calls per minute and tokens per day, global USD per day.
def check_limits(session: Session, user_id: UUID) -> None:
    """Raise RateLimited (429) when a rate limit or a budget is used up."""
    settings = get_settings()
    now = datetime.now(UTC)
    if rules.over_rate_limit(
        service.calls_last_minute(session, user_id, now), settings.ai_rate_limit_per_min
    ):
        raise RateLimited(
            "RATE_LIMITED", "You are asking very quickly. Please wait a minute and try again.", 429
        )
    over_tokens = rules.over_token_budget(
        service.tokens_today(session, user_id, now), settings.ai_daily_tokens_per_user
    )
    over_usd = rules.over_daily_budget(
        service.spent_today(session, now), Decimal(str(settings.llm_daily_budget_usd))
    )
    if over_tokens or over_usd:
        raise RateLimited(
            "AI_BUDGET_EXCEEDED",
            "The assistant has reached its daily limit. Please try later.",
            429,
        )


# Call the configured provider once; map failures to AiUnavailable.
def call_provider(
    prompt: prompts.Prompt, prompt_name: str, variables: dict, output_model: type[T], model: str
) -> anthropic_provider.ProviderResult:
    """Run the configured provider and return its output and token usage."""
    settings = get_settings()
    try:
        if settings.llm_provider == "fake":
            return anthropic_provider.ProviderResult(fake.call(prompt_name, variables), 0, 0)
        if settings.llm_provider == "down":
            return anthropic_provider.ProviderResult(down.call(prompt_name, variables), 0, 0)
        if settings.llm_provider == "anthropic":
            client = anthropic_provider.make_client(
                settings.llm_api_key, settings.llm_timeout_seconds
            )
            return anthropic_provider.call(
                prompt,
                output_model,
                model,
                settings.llm_max_tokens,
                client,
                validation_error=variables.get("validation_error"),
            )
        if settings.llm_provider in openai_compatible_provider.BASE_URLS:
            client = openai_compatible_provider.make_client(
                openai_compatible_provider.BASE_URLS[settings.llm_provider],
                settings.llm_api_key,
                settings.llm_timeout_seconds,
            )
            return openai_compatible_provider.call(
                prompt,
                output_model,
                model,
                settings.llm_max_tokens,
                client,
                validation_error=variables.get("validation_error"),
            )
    except TimeoutError:
        raise AiUnavailable("timeout") from None
    except anthropic_provider.ProviderError:
        raise AiUnavailable("provider_error") from None
    raise AiUnavailable("provider_error")


# Prices (USD per million tokens) for a tier, from config.
def tier_prices(tier: str) -> tuple[Decimal, Decimal]:
    """Return (input price, output price) for the small or mid tier."""
    settings = get_settings()
    if tier == "small":
        return (
            Decimal(str(settings.llm_price_in_small_per_mtok)),
            Decimal(str(settings.llm_price_out_small_per_mtok)),
        )
    return (
        Decimal(str(settings.llm_price_in_mid_per_mtok)),
        Decimal(str(settings.llm_price_out_mid_per_mtok)),
    )


# Render the prompt, call the model, validate; one retry on invalid output.
def complete(
    trace: AiTrace,
    prompt_name: str,
    variables: dict,
    output_model: type[T],
    tier: Literal["small", "mid"],
) -> T:
    """Return a validated output_model instance or raise AiUnavailable."""
    settings = get_settings()
    model = settings.llm_model_small if tier == "small" else settings.llm_model
    trace.models.append(
        model
        if settings.llm_provider not in ("fake", "down")
        else f"{tier}:{settings.llm_provider}"
    )
    for attempt in range(2):
        prompt = prompts.load_prompt(prompt_name, variables)
        if attempt == 0:
            trace.prompt_versions.append(f"{prompt.name}.v{prompt.version}")
        result = call_provider(prompt, prompt_name, variables, output_model, model)
        trace.input_tokens += result.input_tokens
        trace.output_tokens += result.output_tokens
        trace.cost_usd += rules.cost_usd(
            result.input_tokens, result.output_tokens, *tier_prices(tier)
        )
        if guards.contains_canary(str(result.output)):
            trace.guard_hits.append("OUT-7")
            raise AiUnavailable("invalid_output")
        try:
            return output_model.model_validate(result.output)
        except ValidationError as error:
            trace.guard_hits.append("OUT-1")
            variables = {**variables, "validation_error": str(error)}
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
