import sqlite3
from pathlib import Path

import discord

from questions import APPLICATION_QUESTIONS
from settings import MAX_OPEN_TICKETS, TICKET_CATEGORY_NAME
from ticket_state import ensure_ticket_state
from ticket_messages import OPENING_MESSAGES


TICKET_COUNTER_PATH = Path(__file__).with_name("ticket_counter.sqlite3")


def read_ticket_metadata(topic: str | None) -> dict[str, str]:
    if not topic:
        return {}

    metadata: dict[str, str] = {}
    for part in topic.split(";"):
        key, separator, value = part.partition("=")
        if separator:
            metadata[key] = value
    return metadata


def next_ticket_number() -> int:
    connection = sqlite3.connect(TICKET_COUNTER_PATH)
    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS ticket_counter (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    last_number INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                "INSERT OR IGNORE INTO ticket_counter (id, last_number) VALUES (1, 0)"
            )
            connection.execute(
                "UPDATE ticket_counter SET last_number = last_number + 1 WHERE id = 1"
            )
            row = connection.execute(
                "SELECT last_number FROM ticket_counter WHERE id = 1"
            ).fetchone()
            return int(row[0])
    finally:
        connection.close()


async def create_ticket(
    interaction: discord.Interaction,
    application: dict[str, str],
    close_view: discord.ui.View,
) -> discord.TextChannel | None:
    guild = interaction.guild
    member = interaction.user

    if guild is None or not isinstance(member, discord.Member):
        await interaction.response.send_message(
            "Tickets can only be opened in a server.", ephemeral=True
        )
        return

    staff_role = discord.utils.get(guild.roles, name=application["staff_role"])
    if staff_role is None:
        await interaction.response.send_message(
            f"I couldn't find the **{application['staff_role']}** role.", ephemeral=True
        )
        return

    active_tickets = [
        channel
        for channel in guild.text_channels
        if read_ticket_metadata(channel.topic).get("ticket_owner_id") == str(member.id)
    ]
    if len(active_tickets) >= MAX_OPEN_TICKETS:
        await interaction.response.send_message(
            f"You already have the maximum number of open tickets ({MAX_OPEN_TICKETS}).",
            ephemeral=True,
        )
        return

    await interaction.response.defer(ephemeral=True, thinking=True)

    category = discord.utils.get(guild.categories, name=TICKET_CATEGORY_NAME)
    if category is None:
        category = await guild.create_category(TICKET_CATEGORY_NAME)

    ticket_number = next_ticket_number()
    ticket_label = f"Ticket-{ticket_number:04d}"
    ticket_topic = (
        f"ticket_type={application['key']};ticket_owner_id={member.id};"
        f"ticket_number={ticket_number};question_index=0;"
        f"human_help_enabled={int(application.get('human_help_enabled', False))}"
    )

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        member: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
        ),
        staff_role: discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
        ),
    }
    if guild.me is not None:
        overwrites[guild.me] = discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
            manage_channels=True,
        )

    ticket_channel = await guild.create_text_channel(
        name=f"ticket-{ticket_number:04d}",
        category=category,
        topic=ticket_topic,
        overwrites=overwrites,
        reason=f"{ticket_label} opened by {member} ({member.id})",
    )
    ensure_ticket_state(ticket_channel.id)
    opening_message = OPENING_MESSAGES.get(
        application["key"],
        "Welcome, {applicant_mention}! {staff_mention} will help you here. "
        "Use the button below to close and delete this ticket.",
    ).format(
        applicant_mention=member.mention,
        staff_mention=staff_role.mention,
        application_label=application["label"],
    )
    await ticket_channel.send(
        f"## {ticket_label} · {application['label']}\n{opening_message}",
        view=close_view,
    )
    questions = APPLICATION_QUESTIONS.get(application["key"], [])
    if questions:
        await ticket_channel.send(f"**Question 1/{len(questions)}:** {questions[0]}")
    await interaction.followup.send(
        f"Your **{ticket_label}** is ready: {ticket_channel.mention}",
        ephemeral=True,
    )
    return ticket_channel
