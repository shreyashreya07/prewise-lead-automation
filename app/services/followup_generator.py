
def generate_followup_message(lead):
    """
    Generate a personalized follow-up draft using only
    information already stored for the lead.

    This function does not send messages.
    """

    name = (lead.name or "").strip() or "there"
    requirement = (lead.requirement or "").strip()
    timeline = (lead.timeline or "").strip()

    message = f"Hello {name},\n\nThank you for your interest."

    if requirement:
        message += (
            f" We understand that you are looking for "
            f"{requirement}."
        )

    if timeline:
        message += (
            f" We have noted your expected timeline "
            f"of {timeline}."
        )

    message += (
        "\n\nCould you let us know if you would like "
        "to discuss your requirements further?\n\n"
        "Thank you."
    )

    return message
