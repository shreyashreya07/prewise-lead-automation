
from app.agents.lead_router import route_lead


def test_human_request_triggers_handover():
    result = route_lead(
        "Hot",
        0.95,
        "I want to speak to a human."
    )

    assert result["status"] == "Human Review"
    assert result["handover"] is True
    assert result["automated_followup_allowed"] is False
    assert result["escalation_category"] == "human_request"


def test_complaint_triggers_handover():
    result = route_lead(
        "Hot",
        0.95,
        "I want to make a complaint."
    )

    assert result["status"] == "Human Review"
    assert result["handover"] is True
    assert result["escalation_category"] == "complaint"


def test_legal_message_triggers_handover():
    result = route_lead(
        "Hot",
        0.95,
        "I will send a legal notice."
    )

    assert result["status"] == "Human Review"
    assert result["escalation_category"] == "legal"


def test_fraud_message_triggers_handover():
    result = route_lead(
        "Hot",
        0.95,
        "I want to report fraud."
    )

    assert result["status"] == "Human Review"
    assert result["escalation_category"] == "fraud_or_abuse"


def test_low_confidence_triggers_handover():
    result = route_lead(
        "Hot",
        0.40,
        "I need a website."
    )

    assert result["status"] == "Human Review"
    assert result["escalation_category"] == "low_confidence"
    assert result["automated_followup_allowed"] is False


def test_normal_hot_lead_does_not_escalate():
    result = route_lead(
        "Hot",
        0.95,
        "I need an ecommerce website."
    )

    assert result["status"] == "Qualified"
    assert result["handover"] is False
