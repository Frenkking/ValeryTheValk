from typing import Any


# Each panel can contain one or more application options.
# Add another option inside a panel's "applications" list to show it there.
# Set embed_color as a hex color (for example, "#5865F2").
# Set button_style to primary, secondary, success, or danger.
# Set button_label inside an application to customize its panel button text.
# Set dropdown_placeholder on a panel to customize its dropdown prompt.
# Set panel_style on each panel to "buttons" or "dropdown".
PANELS: list[dict[str, Any]] = [
    {
        "key": "clan_applications",
        "label": "Clan Applications",
        "description":  "Welcome to the Valks community discord!\n"
                        "Apply to any of our clans press the 'Create Application' button found below.\n"
                        "You'll be prompted to complete a short questionnaire as part of your application. Please ensure all questions are answered accurately",
        "embed_color": "#388E3C",
        "button_style": "primary",
        "dropdown_placeholder": "Choose a clan",
        "panel_style": "dropdown",
        "ticket_category": "Clan Applications",
        "human_help_enabled": True,
        "applications": [
            {
                "key": "IMV_application",
                "label": "IMissValks",
                "staff_role": "IMV Leadership",
                "questionnaire_enabled": True,
                "questionnaire_key": "clan_applications",
            },
            {
                "key": "VV_application",
                "label": "Valks Vanguard",
                "staff_role": "VV Leadership",
                "questionnaire_enabled": True,
                "questionnaire_key": "clan_applications",
            },
            {
                "key": "WL_application",
                "label": "Warlock",
                "staff_role": "WL Leadership",
                "questionnaire_enabled": True,
                "questionnaire_key": "clan_applications",
            },
            {
                "key": "SD_application",
                "label": "Shield",
                "staff_role": "SD Leadership",
                "questionnaire_enabled": True,
                "questionnaire_key": "clan_applications",
            },
            {
                "key": "VL_application",
                "label": "Valks Legacy",
                "staff_role": "VL Leadership",
                "questionnaire_enabled": True,
                "questionnaire_key": "clan_applications",
            },
        ],
    },
    {
        "key": "support",
        "label": "Support",
        "description":  "Our support channel is limited to server matters only, do not make a ticket for clan matters. Here are some examples:\n \n"
                        "<:bullet:1471585134007419028>Bugs on bots.\n"
                        "<:bullet:1471585134007419028>Misconduct of any member\n"
                        "<:bullet:1471585134007419028>Missing channels\n"
                        "<:bullet:1471585134007419028>Feedback (a lot of it).\n \n"

                        "Use <#1471586770167529492> for suggestions!",
        "embed_color": "#5865F2",
        "button_style": "primary",
        "dropdown_placeholder": "Choose a support option",
        "panel_style": "buttons",
        "ticket_category": "Support Tickets",
        "human_help_enabled": False,
        "applications": [
            {
                "key": "support",
                "label": "Support",
                "button_label": "Contact Support",
                "ping_staff_on_create": False,
                "staff_role": "Admin",
                "questionnaire_enabled": True,
                "questionnaire_key": "support",
            },
        ],
    },
    {
        "key": "giveaways",
        "label": "Giveaways",
        "description":  "ONLY use this panel to CLAIM tickets, any other panels used for claiming tickets will be deleted!\n"
                        "If you wish to host a giveaway, contact the staff team through <#1471583792794833119>. ",
        "embed_color": "#FFD700",
        "button_style": "primary",
        "dropdown_placeholder": "Choose a giveaway option",
        "panel_style": "buttons",
        "ticket_category": "Misc Tickets",
        "human_help_enabled": False,
        "applications": [
            {
                "key": "giveaways",
                "label": "Giveaways",
                "button_label": "Claim a giveaway",
                "staff_role": "Giveaway Host",
                "questionnaire_enabled": True,
                "questionnaire_key": "giveaways",
                "opening_images": [
                    "ticket_images/giveaway1.png",
                    "ticket_images/giveaway2.png",
                    "ticket_images/giveaway3.png",
                ],
            },
        ],
    },
]


def get_panel(key: str) -> dict[str, Any] | None:
    panel = next((panel for panel in PANELS if panel["key"] == key), None)
    if panel is None:
        return None

    return {
        **panel,
        "applications": [
            {
                **application,
                "button_style": application.get(
                    "button_style", panel.get("button_style", "primary")
                ),
                "ticket_category": application.get(
                    "ticket_category", panel.get("ticket_category", "Tickets")
                ),
                "human_help_enabled": application.get(
                    "human_help_enabled", panel.get("human_help_enabled", False)
                ),
            }
            for application in panel["applications"]
        ],
    }


def all_applications() -> list[dict[str, Any]]:
    return [
        {
            **application,
            "button_style": application.get(
                "button_style", panel.get("button_style", "primary")
            ),
            "ticket_category": application.get(
                "ticket_category", panel.get("ticket_category", "Tickets")
            ),
            "human_help_enabled": application.get(
                "human_help_enabled", panel.get("human_help_enabled", False)
            ),
        }
        for panel in PANELS
        for application in panel["applications"]
    ]


def get_application(key: str) -> dict[str, Any] | None:
    return next(
        (application for application in all_applications() if application["key"] == key),
        None,
    )


