
import re

from app.schemas.lead_schema import LeadInput


def normalize_email(email: str | None) -> str | None:
    if not isinstance(email, str):
        return None

    normalized = email.strip().lower()

    return normalized or None


def normalize_phone(phone: str | None) -> str | None:
    if not isinstance(phone, str):
        return None

    value = phone.strip()

    if not value:
        return None

    digits = re.sub(r"\D", "", value)

    if not digits:
        return None

    if value.startswith("+"):
        return f"+{digits}"

    return digits


def _clean_optional_text(value):
    if not isinstance(value, str):
        return None

    value = value.strip()

    return value or None


def normalize_common_fields(data: dict) -> dict:
    return {
        "email": normalize_email(data.get("email")),
        "phone": normalize_phone(data.get("phone")),
        "company": _clean_optional_text(data.get("company")),
        "message": (
            data.get("message").strip()
            if isinstance(data.get("message"), str)
            else ""
        ),
    }


def normalize_instagram(data: dict) -> LeadInput:
    common = normalize_common_fields(data)

    return LeadInput(
        source="instagram",
        name=_clean_optional_text(data.get("username")),
        **common,
    )


def normalize_website(data: dict) -> LeadInput:
    common = normalize_common_fields(data)

    return LeadInput(
        source="website",
        name=_clean_optional_text(data.get("name")),
        **common,
    )
