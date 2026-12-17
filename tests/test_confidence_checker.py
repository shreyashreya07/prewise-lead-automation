
from app.agents.lead_qualifier import qualify_lead
from app.agents.confidence_checker import calculate_confidence


def test_complete_lead_confidence():

    message = (
        "I need an ecommerce website. "
        "My budget is 80000 and I want it within one month. "
        "I am the owner."
    )

    qualification = qualify_lead(message)

    confidence = calculate_confidence(qualification)

    print("Complete lead confidence:", confidence)

    assert confidence == 1.0


def test_incomplete_lead_confidence():

    message = "I need a website."

    qualification = qualify_lead(message)

    confidence = calculate_confidence(qualification)

    print("Incomplete lead confidence:", confidence)

    assert confidence == 0.25
