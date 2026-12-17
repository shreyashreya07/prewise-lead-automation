
import re
from app.schemas.lead_schema import LeadQualification


def extract_budget(message: str):
    """
    Extract only explicitly stated budget amounts.
    Uncertain budget statements are not treated as confirmed.
    """

    text = message.lower()

    patterns = [
        r"(?:budget|cost|price|investment)\s*(?:is|of|around|:)?\s*₹?\s*([\d,]+)",
        r"₹\s*([\d,]+)",
        r"\b([\d,]+)\s*(?:rupees|inr)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            preceding_text = text[max(0, match.start() - 35):match.start()]

            uncertainty_phrases = [
                "may be",
                "might be",
                "not sure",
                "possibly",
                "maybe",
                "could be",
            ]

            if any(
                phrase in preceding_text
                for phrase in uncertainty_phrases
            ):
                return None

            return float(match.group(1).replace(",", ""))

    return None


def extract_timeline(message: str):
    """Extract explicitly stated project timelines."""

    text = message.lower()

    number = (
        r"(?:\d+|one|two|three|four|five|six|seven|"
        r"eight|nine|ten)"
    )

    duration = r"(?:days?|weeks?|months?)"

    patterns = [
        rf"\bwithin\s+({number}\s+{duration})\b",
        rf"\b({number}\s+{duration})\b",
        r"\b(asap|immediately|urgent|soon)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            return match.group(1)

    return None


def extract_requirement(message: str):
    text = message.lower()

    requirements = [
        "ecommerce website",
        "business website",
        "mobile application",
        "web application",
        "website",
        "mobile app",
        "software development",
    ]

    for requirement in requirements:
        if requirement in text:
            return requirement

    return None


def extract_decision_maker(message: str):
    text = message.lower()

    negative_phrases = [
        "i am not the decision maker",
        "my manager will decide",
        "my boss will decide",
    ]

    positive_phrases = [
        "i am the owner",
        "i am the founder",
        "i am the decision maker",
        "i make the final decision",
    ]

    if any(phrase in text for phrase in negative_phrases):
        return False

    if any(phrase in text for phrase in positive_phrases):
        return True

    return None


def qualify_lead(message: str):
    """
    Extract qualification information.
    Missing or uncertain information is not invented.
    """

    requirement = extract_requirement(message)
    budget = extract_budget(message)
    timeline = extract_timeline(message)
    decision_maker = extract_decision_maker(message)

    missing_information = []

    if not requirement:
        missing_information.append("requirement")

    if budget is None:
        missing_information.append("budget")

    if not timeline:
        missing_information.append("timeline")

    if decision_maker is None:
        missing_information.append("decision_maker")

    return LeadQualification(
        requirement=requirement,
        budget=budget,
        timeline=timeline,
        decision_maker=decision_maker,
        missing_information=missing_information,
    )


def generate_clarification_questions(qualification):
    """
    Generate at most two questions based on missing information.

    These are draft suggestions only. They are not sent to customers.
    """

    question_templates = {
        "requirement": (
            "Could you briefly describe the product or service "
            "you are looking to develop?"
        ),
        "budget": (
            "Do you have an estimated budget range for this project?"
        ),
        "timeline": (
            "When would you ideally like the project to be completed?"
        ),
        "decision_maker": (
            "Will you be involved in making the final project decision?"
        ),
    }

    questions = []

    for field in qualification.missing_information:
        question = question_templates.get(field)

        if question:
            questions.append(question)

        if len(questions) == 2:
            break

    return questions
