
import pytest

from app.agents.lead_router import validate_status_transition


def test_valid_transition():
    assert validate_status_transition(
        "New",
        "Qualified"
    ) is True


def test_human_review_transition():
    assert validate_status_transition(
        "New",
        "Human Review"
    ) is True


def test_invalid_transition():
    with pytest.raises(ValueError):
        validate_status_transition(
            "New",
            "Converted"
        )


def test_converted_is_terminal():
    with pytest.raises(ValueError):
        validate_status_transition(
            "Converted",
            "Follow-up"
        )


def test_unknown_status():
    with pytest.raises(ValueError):
        validate_status_transition(
            "Unknown",
            "Qualified"
        )
