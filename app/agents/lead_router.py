
VALID_STATUSES = {
    "New",
    "Qualified",
    "Follow-up",
    "Nurture",
    "Human Review",
    "Contacted",
    "Meeting Booked",
    "Converted",
    "Lost",
}

ALLOWED_TRANSITIONS = {
    "New": {
        "Qualified", "Follow-up", "Nurture", "Human Review",
    },
    "Qualified": {
        "Follow-up", "Human Review", "Meeting Booked",
        "Converted", "Lost",
    },
    "Follow-up": {
        "Qualified", "Nurture", "Human Review",
        "Meeting Booked", "Converted", "Lost",
    },
    "Nurture": {
        "Follow-up", "Qualified", "Human Review", "Lost",
    },
    "Human Review": {
        "Qualified", "Follow-up", "Nurture", "Lost",
    },
    "Contacted": {
        "Follow-up", "Meeting Booked", "Human Review", "Lost",
    },
    "Meeting Booked": {
        "Qualified", "Converted", "Lost", "Human Review",
    },
    "Converted": set(),
    "Lost": set(),
}


ESCALATION_RULES = {
    "human_request": [
        "speak to a human",
        "talk to a person",
        "human support",
        "talk to an agent",
        "speak to an agent",
        "connect me with a human",
        "connect me to a human",
        "human agent",
        "speak with a person",
        "talk with a human",
    ],
    "complaint": [
        "complaint",
        "complain",
        "want to complain",
        "unhappy with the service",
        "not satisfied",
        "poor service",
        "dissatisfied with the service",
    ],
    "legal": [
        "legal notice",
        "lawyer",
        "legal action",
    ],
    "fraud_or_abuse": [
        "fraud",
        "abuse",
        "scam",
    ],
}


def _get_escalation_category(message):
    text = message.lower()

    for category, keywords in ESCALATION_RULES.items():
        if any(keyword in text for keyword in keywords):
            return category

    return None


def _human_review_response(reason, category):
    return {
        "status": "Human Review",
        "action": "Escalate to human immediately",
        "reason": reason,
        "handover": True,
        "handover_queue": "Human Review Queue",
        "escalation_category": category,
        "priority": "High",
        "automated_followup_allowed": False,
    }


def route_lead(score, confidence, message=""):
    """
    Route leads using score, confidence and message content.

    Sensitive requests and low-confidence leads receive
    human review before normal lead routing.
    """

    escalation_category = _get_escalation_category(message)

    if escalation_category:
        return _human_review_response(
            reason="Sensitive message or human assistance requested",
            category=escalation_category,
        )

    if confidence < 0.70:
        return _human_review_response(
            reason="Low qualification confidence",
            category="low_confidence",
        )

    if score == "Hot":
        return {
            "status": "Qualified",
            "action": "Start consultation booking conversation",
            "reason": "High-priority lead",
            "handover": False,
            "automated_followup_allowed": True,
        }

    if score == "Warm":
        return {
            "status": "Follow-up",
            "action": "Send personalised follow-up",
            "reason": "Potential lead needs more information",
            "handover": False,
            "automated_followup_allowed": True,
        }

    return {
        "status": "Nurture",
        "action": "Add lead to nurture process",
        "reason": "Low-priority lead",
        "handover": False,
        "automated_followup_allowed": True,
    }


def validate_status_transition(current_status, new_status):
    if current_status not in VALID_STATUSES:
        raise ValueError(
            f"Unknown current status: {current_status}"
        )

    if new_status not in VALID_STATUSES:
        raise ValueError(
            f"Unknown new status: {new_status}"
        )

    if new_status not in ALLOWED_TRANSITIONS[current_status]:
        raise ValueError(
            f"Invalid status transition: "
            f"{current_status} -> {new_status}"
        )

    return True
