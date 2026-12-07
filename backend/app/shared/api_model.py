"""Base class for every request and response model: camelCase JSON, snake_case Python."""

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

T = TypeVar("T")


class ApiModel(BaseModel):
    """Pydantic model that reads and writes camelCase JSON."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Page(ApiModel, Generic[T]):
    """List response shape (MAIN_PLAN 8.3)."""

    items: list[T]
    page: int
    size: int
    total: int
