
from app.agents.lead_qualifier import qualify_lead


def test_complete_lead():
    message = (
        "I need an ecommerce website. "
        "My budget is 80000 and I want it within one month. "
        "I am the owner."
    )

    result = qualify_lead(message)

    print("\nComplete Lead:")
    print(result.model_dump())

    assert result.requirement == "ecommerce website"
    assert result.budget == 80000
    assert result.timeline == "one month"
    assert result.decision_maker is True


def test_incomplete_lead():
    message = "I need a website."

    result = qualify_lead(message)

    print("\nIncomplete Lead:")
    print(result.model_dump())

    assert result.requirement == "website"
    assert result.budget is None
    assert "budget" in result.missing_information
    assert "timeline" in result.missing_information
