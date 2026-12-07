"""Knowledge models: what the answer step returns (MAIN_PLAN 12a.4). Owner: Track C."""

from pydantic import BaseModel


class GroundedAnswer(BaseModel):
    """The model's answer plus the ids of the chunks it used."""

    answer: str
    used_ids: list[str]
    answerable: bool
