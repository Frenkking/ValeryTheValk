from typing import Any

from settings import PANEL_STYLE


# Each panel can contain one or more application options.
# Add another option inside a panel's "applications" list to show it there.
PANELS: list[dict[str, Any]] = [
    {
        "key": "clan_applications",
        "label": "Clan Applications",
        "panel_style": PANEL_STYLE,
        "human_help_enabled": True,
        "applications": [
            {
                "key": "clan_applications",
                "label": "Clan Application",
                "staff_role": "Alliance Leaders",
            },
            {
                "key": "clan_transfer",
                "label": "Clan Transfer Application",
                "staff_role": "Alliance Leaders",
            },
        ],
    },
    {
        "key": "support",
        "label": "Support",
        "panel_style": "buttons",
        "human_help_enabled": False,
        "applications": [
            {
                "key": "support",
                "label": "Support",
                "staff_role": "Alliance Leaders",
            },
        ],
    },
    {
        "key": "giveaways",
        "label": "Giveaways",
        "panel_style": "buttons",
        "human_help_enabled": False,
        "applications": [
            {
                "key": "giveaways",
                "label": "Giveaways",
                "staff_role": "Alliance Leaders",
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
