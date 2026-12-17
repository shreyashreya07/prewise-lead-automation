
from app.agents.lead_qualifier import qualify_lead
from app.agents.lead_scorer import score_lead


def test_hot_lead():
    message = (
        "I need an ecommerce website. "
        "My budget is 80000 and I want it within one month. "
        "I am the owner."
    )

    qualification = qualify_lead(message)

    result = score_lead(
        qualification,
        email="rahul@example.com"
    )

    print("\nHot Lead Result:")
    print(result)

    assert result["score_points"] == 100
    assert result["score"] == "Hot"


def test_cold_lead():
    message = "I am just exploring website development."

    qualification = qualify_lead(message)

    result = score_lead(qualification)

    print("\nCold Lead Result:")
    print(result)

    assert result["score_points"] == 25
    assert result["score"] == "Cold"
