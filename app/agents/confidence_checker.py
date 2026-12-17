
def calculate_confidence(qualification):

    total_fields = 4

    available_fields = 0

    if qualification.requirement:
        available_fields += 1

    if qualification.budget is not None:
        available_fields += 1

    if qualification.timeline:
        available_fields += 1

    if qualification.decision_maker is not None:
        available_fields += 1

    confidence = available_fields / total_fields

    return round(confidence, 2)
