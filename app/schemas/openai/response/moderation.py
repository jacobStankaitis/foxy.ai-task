from typing import Optional, Any

from pydantic import BaseModel, model_validator


def hyphenize(field: str) -> str:
    return field.replace("_", "-")


class ModerationCategoryScores(BaseModel):
    sexual: Optional[float] = None
    hate: Optional[float] = None
    harassment: Optional[float] = None
    self_harm: Optional[float] = None
    violence: Optional[float] = None

    class Config:
        alias_generator = hyphenize
        populate_by_name = True
        loc_by_alias = False

    @model_validator(mode="before")
    def map_self_harm(cls, values: dict[str, Any]) -> dict[str, Any]:
        if "self-harm" in values:
            values["self_harm"] = values.pop("self-harm")
        return values


class ModerationResponse(BaseModel):
    flagged: bool
    categories: dict[str, bool]
    category_scores: ModerationCategoryScores

    class Config:
        populate_by_name = True
