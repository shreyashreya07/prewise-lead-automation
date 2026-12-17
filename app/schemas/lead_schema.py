
from typing import Literal
import re

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


def validate_email_value(value):
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("Email must be a string.")

    value = value.strip().lower()

    if not value:
        return None

    if len(value) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        value,
    ):
        raise ValueError("Please provide a valid email address.")

    return value


class LeadInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    source: Literal["instagram", "website"]
    name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=30)
    company: str | None = Field(default=None, max_length=160)
    message: str = Field(min_length=1, max_length=5000)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        return validate_email_value(value)

    @field_validator("name", "phone", "company", mode="before")
    @classmethod
    def empty_strings_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


class LeadWebhookBase(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="allow",
    )

    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=30)
    company: str | None = Field(default=None, max_length=160)
    message: str = Field(min_length=1, max_length=5000)
    event_id: str | None = Field(default=None, max_length=200)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        return validate_email_value(value)


class InstagramWebhookPayload(LeadWebhookBase):
    username: str | None = Field(default=None, max_length=120)


class WebsiteWebhookPayload(LeadWebhookBase):
    name: str | None = Field(default=None, max_length=120)


class LeadQualification(BaseModel):
    requirement: str | None = None
    budget: float | None = None
    timeline: str | None = None
    decision_maker: bool | None = None
    location: str | None = None
    missing_information: list[str] = Field(default_factory=list)


class LeadResponse(BaseModel):
    lead_id: int
    score: str
    confidence: float
    status: str
    reason: str
    clarification_questions: list[str] = Field(default_factory=list)
