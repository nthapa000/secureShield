"""Request models for the AI admin routes."""

from app.shared.api_model import ApiModel


class SwitchUpdate(ApiModel):
    """Body of PUT /api/admin/ai-switches/{module}."""

    enabled: bool
