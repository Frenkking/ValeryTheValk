import discord

from applications import get_application
from human_help import HumanHelpManager
from settings import PANEL_STYLE
from ticket_state import delete_ticket_state
from ticketing import create_ticket, ticket_metadata_for


BUTTON_STYLES = {
    "primary": discord.ButtonStyle.primary,
    "secondary": discord.ButtonStyle.secondary,
    "success": discord.ButtonStyle.success,
    "danger": discord.ButtonStyle.danger,
}


class ApplicationButton(discord.ui.Button):
    def __init__(
        self, application: dict[str, str], help_manager: HumanHelpManager
    ) -> None:
        self.application_config = application
        self.help_manager = help_manager
        custom_id = (
            "tickets:open_clan_application"
            if application["key"] == "clan_applications"
            else f"tickets:open:{application['key']}"
        )
        super().__init__(
            label=application.get("button_label", application["label"]),
            style=BUTTON_STYLES.get(
                str(application.get("button_style", "primary")).lower(),
                discord.ButtonStyle.primary,
            ),
            custom_id=custom_id,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        channel = await create_ticket(
            interaction, self.application_config, CloseTicketView()
        )
        if channel is not None and self.application_config.get("human_help_enabled"):
            await self.help_manager.schedule(channel)


class ApplicationSelect(discord.ui.Select):
    def __init__(
        self,
        applications: list[dict[str, str]],
        help_manager: HumanHelpManager,
        placeholder: str,
    ) -> None:
        self.help_manager = help_manager
        options = [
            discord.SelectOption(
                label=application.get("button_label", application["label"]),
                value=application["key"],
            )
            for application in applications
        ]
        super().__init__(
            placeholder=placeholder,
            min_values=1,
            max_values=1,
            options=options,
            custom_id="tickets:choose_application",
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        application = get_application(self.values[0])
        if application is None:
            await interaction.response.send_message(
                "That application option is no longer available.", ephemeral=True
            )
            return
        channel = await create_ticket(interaction, application, CloseTicketView())
        if channel is not None and application.get("human_help_enabled"):
            await self.help_manager.schedule(channel)


class TicketPanelView(discord.ui.View):
    def __init__(
        self,
        applications: list[dict[str, str]],
        style: str = PANEL_STYLE,
        help_manager: HumanHelpManager | None = None,
        dropdown_placeholder: str = "Choose an application",
    ) -> None:
        super().__init__(timeout=None)
        self.help_manager = help_manager or HumanHelpManager()
        if style == "buttons":
            for application in applications:
                self.add_item(ApplicationButton(application, self.help_manager))
        else:
            self.add_item(
                ApplicationSelect(
                    applications, self.help_manager, dropdown_placeholder
                )
            )


class CloseConfirmationView(discord.ui.View):
    def __init__(self, channel_id: int, requester_id: int) -> None:
        super().__init__(timeout=120)
        self.channel_id = channel_id
        self.requester_id = requester_id

    @discord.ui.button(label="Yes, delete ticket", style=discord.ButtonStyle.danger)
    async def confirm_delete(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if interaction.user.id != self.requester_id:
            await interaction.response.send_message(
                "Only the person who started this confirmation can use it.",
                ephemeral=True,
            )
            return

        guild = interaction.guild
        member = interaction.user
        channel = guild.get_channel(self.channel_id) if guild is not None else None
        if (
            guild is None
            or not isinstance(member, discord.Member)
            or not isinstance(channel, discord.TextChannel)
        ):
            await interaction.response.edit_message(
                content="This ticket is no longer available.", view=None
            )
            return

        metadata = ticket_metadata_for(channel)
        application = get_application(metadata.get("ticket_type", ""))
        owner_id = metadata.get("ticket_owner_id")
        if application is None or owner_id is None:
            await interaction.response.edit_message(
                content="This ticket is no longer available.", view=None
            )
            return

        staff_role = discord.utils.get(guild.roles, name=application["staff_role"])
        is_staff = staff_role is not None and staff_role in member.roles
        is_admin = member.guild_permissions.administrator
        if str(member.id) != owner_id and not is_staff and not is_admin:
            await interaction.response.edit_message(
                content="You no longer have permission to close this ticket.",
                view=None,
            )
            return

        await interaction.response.edit_message(
            content="Confirmed. Deleting the ticket…", view=None
        )
        await channel.delete(reason=f"Ticket closed by {member} ({member.id})")
        delete_ticket_state(channel.id)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel_delete(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        if interaction.user.id != self.requester_id:
            await interaction.response.send_message(
                "Only the person who started this confirmation can use it.",
                ephemeral=True,
            )
            return
        await interaction.response.edit_message(
            content="Ticket deletion cancelled.", view=None
        )
        self.stop()


class CloseTicketView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Close and delete ticket",
        style=discord.ButtonStyle.danger,
        custom_id="tickets:close_clan_application",
    )
    async def close_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        guild = interaction.guild
        channel = interaction.channel
        member = interaction.user

        if (
            guild is None
            or not isinstance(channel, discord.TextChannel)
            or not isinstance(member, discord.Member)
        ):
            await interaction.response.send_message(
                "This button isn't attached to an active ticket.", ephemeral=True
            )
            return

        metadata = ticket_metadata_for(channel)
        application = get_application(metadata.get("ticket_type", ""))
        owner_id = metadata.get("ticket_owner_id")
        if application is None or owner_id is None:
            await interaction.response.send_message(
                "This button isn't attached to an active ticket.", ephemeral=True
            )
            return

        staff_role = discord.utils.get(guild.roles, name=application["staff_role"])
        is_staff = staff_role is not None and staff_role in member.roles
        is_admin = member.guild_permissions.administrator
        if str(member.id) != owner_id and not is_staff and not is_admin:
            await interaction.response.send_message(
                "Only the ticket owner or staff can close this ticket.",
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            f"Are you sure you want to delete **#{channel.name}**?",
            view=CloseConfirmationView(channel.id, member.id),
            ephemeral=True,
        )
