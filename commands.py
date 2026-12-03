from typing import Any

import discord
from discord import app_commands

from applications import PANELS, get_panel
from human_help import HumanHelpManager
from ticket_views import TicketPanelView


def register_commands(client: Any, human_help_manager: HumanHelpManager) -> None:
    @client.tree.command(name="reminder", description="Format a reminder duration")
    @app_commands.describe(
        days="Days (0-31)",
        hours="Hours (0-23)",
        minutes="Minutes (0-59)",
    )
    async def reminder(
        interaction: discord.Interaction,
        days: app_commands.Range[int, 0, 31] | None = None,
        hours: app_commands.Range[int, 0, 23] | None = None,
        minutes: app_commands.Range[int, 0, 59] | None = None,
    ) -> None:
        if days is None and hours is None and minutes is None:
            await interaction.response.send_message(
                "Provide at least one of days, hours, or minutes.", ephemeral=True
            )
            return

        duration = f"{(days or 0):02d}:{(hours or 0):02d}:{(minutes or 0):02d}"
        await interaction.response.send_message(
            f"Reminder duration: `{duration}`", ephemeral=True
        )

    @client.tree.command(name="ping", description="Check if the bot is online")
    async def ping(interaction: discord.Interaction) -> None:
        response_ms = max(
            0.0,
            (discord.utils.utcnow() - interaction.created_at).total_seconds() * 1000,
        )
        await interaction.response.send_message(f"Pong! `{response_ms:.1f} ms`")

    @client.tree.command(
        name="ticket-panel",
        description="Post one application panel in this channel",
    )
    @app_commands.choices(
        panel=[
            app_commands.Choice(name=item["label"], value=item["key"])
            for item in PANELS
        ]
    )
    async def ticket_panel(
        interaction: discord.Interaction,
        panel: app_commands.Choice[str],
    ) -> None:
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            await interaction.response.send_message(
                "The ticket panel can only be posted in a server.", ephemeral=True
            )
            return
        if not member.guild_permissions.administrator:
            await interaction.response.send_message(
                "Only a server administrator can post the ticket panel.", ephemeral=True
            )
            return

        selected_panel = get_panel(panel.value)
        if selected_panel is None:
            await interaction.response.send_message(
                "That panel is no longer available.", ephemeral=True
            )
            return

        configured_color = selected_panel.get("embed_color", "#5865F2")
        embed_color = (
            int(configured_color.lstrip("#"), 16)
            if isinstance(configured_color, str)
            else int(configured_color)
        )
        embed = discord.Embed(
            title=selected_panel["label"],
            description=selected_panel.get(
                "description", "Choose an option below to open a private ticket."
            ),
            color=discord.Color(embed_color),
        )
        await interaction.response.send_message(
            embed=embed,
            view=TicketPanelView(
                selected_panel["applications"],
                selected_panel["panel_style"],
                human_help_manager,
                selected_panel.get("dropdown_placeholder", "Choose an application"),
            ),
        )
