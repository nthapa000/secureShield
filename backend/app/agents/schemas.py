"""Request and response models for the agents module (inherit ApiModel)."""

from app.shared.api_model import ApiModel


class RunRequest(ApiModel):
    """Body of POST /api/agents/runs."""

    goal: str
    claim_no: str | None = None
    policy_no: str | None = None


class DecisionRequest(ApiModel):
    """Body of POST /api/agents/actions/{id}/decision: approve or reject a proposal."""

    decision: str


class SwitchRequest(ApiModel):
    """Body of PUT /api/agents/switches/{agent}."""

    paused: bool


class Phrase(ApiModel):
    """Output schema of the reason-phrasing prompt."""

    reason: str
