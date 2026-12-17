
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


QualificationField = Literal[
    "requirement",
    "budget",
    "timeline",
    "decision_maker",
]


class AILeadExtraction(BaseModel):
    """
    Strict structured output expected from the AI extraction agent.
    Extracted information must be explicitly supported by the lead.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    requirement: str | None
    budget: float | None = Field(ge=0)
    timeline: str | None
    decision_maker: bool | None
    location: str | None

    missing_information: list[QualificationField] = Field(
        description=(
            "Qualification fields whose extracted values are unavailable."
        )
    )

    @field_validator(
        "requirement",
        "timeline",
        "location",
        mode="before",
    )
    @classmethod
    def empty_strings_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None

        return value

    @field_validator("missing_information")
    @classmethod
    def remove_duplicate_missing_fields(cls, value):
        if len(value) != len(set(value)):
            raise ValueError(
                "missing_information cannot contain duplicates."
            )

        return value

    @model_validator(mode="after")
    def validate_missing_information(self):
        expected_missing = set()

        if self.requirement is None:
            expected_missing.add("requirement")

        if self.budget is None:
            expected_missing.add("budget")

        if self.timeline is None:
            expected_missing.add("timeline")

        if self.decision_maker is None:
            expected_missing.add("decision_maker")

        actual_missing = set(self.missing_information)

        if actual_missing != expected_missing:
            raise ValueError(
                "missing_information must match the unavailable "
                "qualification fields."
            )

        return self
