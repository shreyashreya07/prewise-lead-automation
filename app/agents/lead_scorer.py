
def score_lead(qualification, email=None, phone=None):
    points = 0
    reasons = []

    if qualification.requirement:
        points += 25
        reasons.append("Clear business requirement: +25")

    if qualification.budget is not None:
        points += 25
        reasons.append("Budget provided: +25")

    if qualification.timeline:
        points += 20
        reasons.append("Timeline provided: +20")

    if qualification.decision_maker is True:
        points += 20
        reasons.append("Decision maker confirmed: +20")

    if email or phone:
        points += 10
        reasons.append("Contact information provided: +10")

    if points >= 70:
        category = "Hot"
    elif points >= 40:
        category = "Warm"
    else:
        category = "Cold"

    return {
        "score_points": points,
        "score": category,
        "reason": "; ".join(reasons)
    }
