# Edit these opening messages to change what the bot says when a ticket opens.
# Available placeholders: {applicant_mention}, {staff_mention}, {application_label}.
OPENING_MESSAGES = {
    "clan_applications": (
        "Welcome, {applicant_mention}! Please answer the questions below one at a time. "
        "{staff_mention} will review your application. Use the button below to close and delete this ticket."
    ),
    "clan_transfer": (
        "Welcome, {applicant_mention}! Please answer the questions below one at a time. "
        "{staff_mention} will review your application. Use the button below to close and delete this ticket. "
        "Here is a step-by-step guide to find your Supercell ID. Please share he link here."
    ),
    "support": (
        "Welcome, {applicant_mention}! Please describe your issue below. "
        "{staff_mention} will help you here. Use the button below to close and delete this ticket."
    ),
    "giveaways": (
        "Welcome, {applicant_mention}! Please give us the required information, so {staff_mention} can give the prize. "
        "Use the button below to close and delete this ticket."
    ),
}
