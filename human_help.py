import asyncio

import discord

from applications import get_application
from ticket_state import (
    ensure_ticket_state,
    get_human_help_requested,
    save_ticket_metadata,
    set_human_help_message,
    set_human_help_requested,
    take_human_help_state,
)
from ticketing import ticket_metadata_for


HUMAN_HELP_DELAY_SECONDS = 5


def _legacy_state(metadata: dict[str, str]) -> tuple[int, int | None, bool]:
    try:
        question_index = int(metadata.get("question_index", "0"))
    except ValueError:
        question_index = 0
    try:
        help_message_id = int(metadata["human_help_message_id"])
    except (KeyError, ValueError):
        help_message_id = None
    help_requested = metadata.get("human_help_requested") == "1"
    return question_index, help_message_id, help_requested


class HumanHelpView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Human Help",
        style=discord.ButtonStyle.secondary,
        custom_id="tickets:human_help",
    )
    async def request_human_help(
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
                "This button only works inside a ticket.", ephemeral=True
            )
            return

        metadata = ticket_metadata_for(channel)
        application = get_application(metadata.get("ticket_type", ""))
        if metadata.get("human_help_stopped") == "1":
            await interaction.response.send_message(
                "Human Help is no longer available in this ticket.", ephemeral=True
            )
            return
        if (
            application is None
            or metadata.get("human_help_enabled") != "1"
            or metadata.get("ticket_owner_id") != str(member.id)
        ):
            await interaction.response.send_message(
                "Only the ticket owner can request human help here.", ephemeral=True
            )
            return

        question_index, old_message_id, old_requested = _legacy_state(metadata)
        ensure_ticket_state(
            channel.id, question_index, old_message_id, old_requested
        )
        if get_human_help_requested(channel.id):
            await interaction.response.send_message(
                "Staff have already been notified.", ephemeral=True
            )
            return

        staff_role = discord.utils.get(guild.roles, name=application["staff_role"])
        if staff_role is None:
            await interaction.response.send_message(
                f"I couldn't find the **{application['staff_role']}** role.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        set_human_help_requested(channel.id, True)
        metadata["questionnaire_enabled"] = "0"
        metadata["human_help_stopped"] = "1"
        save_ticket_metadata(channel.id, metadata)
        await channel.send(
            f"{staff_role.mention}, {member.mention} asked for human help.",
            allowed_mentions=discord.AllowedMentions(roles=True, users=True),
        )
        if interaction.message is not None:
            try:
                await interaction.message.delete()
            except discord.HTTPException:
                pass
        await interaction.followup.send(
            "Staff have been notified, and the questionnaire has been stopped.",
            ephemeral=True,
        )


class HumanHelpManager:
    def __init__(self) -> None:
        self.tasks: dict[int, asyncio.Task] = {}
        self.locks: dict[int, asyncio.Lock] = {}

    def _lock_for(self, channel_id: int) -> asyncio.Lock:
        if channel_id not in self.locks:
            self.locks[channel_id] = asyncio.Lock()
        return self.locks[channel_id]

    async def reset_for_message(self, channel: discord.TextChannel) -> None:
        async with self._lock_for(channel.id):
            task = self.tasks.pop(channel.id, None)
            if task is not None and task is not asyncio.current_task():
                task.cancel()

            reminder_id, _ = take_human_help_state(channel.id)
            if reminder_id is None:
                return
            try:
                reminder = await channel.fetch_message(reminder_id)
                await reminder.delete()
            except discord.HTTPException:
                pass

    async def schedule(self, channel: discord.TextChannel) -> None:
        async with self._lock_for(channel.id):
            old_task = self.tasks.pop(channel.id, None)
            if old_task is not None and old_task is not asyncio.current_task():
                old_task.cancel()

            task = asyncio.create_task(self._send_reminder(channel))
            self.tasks[channel.id] = task

    async def _send_reminder(self, channel: discord.TextChannel) -> None:
        try:
            await asyncio.sleep(HUMAN_HELP_DELAY_SECONDS)
            async with self._lock_for(channel.id):
                if self.tasks.get(channel.id) is not asyncio.current_task():
                    return

                metadata = ticket_metadata_for(channel)
                if (
                    metadata.get("human_help_enabled") != "1"
                    or metadata.get("human_help_stopped") == "1"
                ):
                    self.tasks.pop(channel.id, None)
                    return

                reminder = await channel.send(
                    "Are you stuck? Call for human help.", view=HumanHelpView()
                )
                set_human_help_message(channel.id, reminder.id)
                self.tasks.pop(channel.id, None)
        except asyncio.CancelledError:
            raise
        except discord.HTTPException:
            self.tasks.pop(channel.id, None)
