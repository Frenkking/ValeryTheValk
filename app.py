import asyncio

import discord
from discord import app_commands

from applications import all_applications, get_application
from commands import register_commands
from human_help import HumanHelpManager, HumanHelpView
from questions import APPLICATION_QUESTIONS
from settings import TOKEN
from ticket_state import (
    ensure_ticket_state,
    get_question_index,
    save_ticket_metadata,
    set_question_index,
)
from ticketing import remove_ticket_topics, ticket_metadata_for
from ticket_views import CloseTicketView, TicketPanelView


class BotClient(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.synced_guild_ids: set[int] = set()

    async def setup_hook(self) -> None:
        # Register both layouts so existing panels keep working if the setting changes.
        applications = all_applications()
        self.add_view(TicketPanelView(applications, "buttons", human_help_manager))
        self.add_view(TicketPanelView(applications, "dropdown", human_help_manager))
        self.add_view(CloseTicketView())
        self.add_view(HumanHelpView())


client = BotClient()
human_help_manager = HumanHelpManager()
register_commands(client, human_help_manager)
message_locks: dict[int, asyncio.Lock] = {}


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


@client.event
async def on_ready() -> None:
    for guild in client.guilds:
        await remove_ticket_topics(guild)
        if guild.id in client.synced_guild_ids:
            continue
        client.tree.copy_global_to(guild=guild)
        await client.tree.sync(guild=guild)
        client.synced_guild_ids.add(guild.id)
        print(f"Synced commands to {guild.name}.")

    print(f"Logged in as {client.user}.")


@client.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot or not isinstance(message.channel, discord.TextChannel):
        return
    lock = message_locks.setdefault(message.channel.id, asyncio.Lock())
    async with lock:
        metadata = ticket_metadata_for(message.channel)
        application_key = metadata.get("ticket_type")
        application = get_application(application_key or "")
        owner_id = metadata.get("ticket_owner_id")
        if application is None or owner_id is None:
            return

        try:
            old_question_index = int(metadata.get("question_index", "0"))
        except ValueError:
            old_question_index = 0
        try:
            old_help_message_id = int(metadata["human_help_message_id"])
        except (KeyError, ValueError):
            old_help_message_id = None
        ensure_ticket_state(
            message.channel.id,
            old_question_index,
            old_help_message_id,
            metadata.get("human_help_requested") == "1",
        )

        help_enabled = metadata.get("human_help_enabled") == "1"
        help_stopped = metadata.get("human_help_stopped") == "1"
        questionnaire_enabled = metadata.get("questionnaire_enabled", "1") == "1"
        questionnaire_key = metadata.get("questionnaire_key", application_key)
        questions = APPLICATION_QUESTIONS.get(questionnaire_key, [])
        current_index = get_question_index(
            message.channel.id, default=old_question_index
        )
        questionnaire_already_done = (
            questionnaire_enabled and bool(questions) and current_index >= len(questions)
        )
        if help_enabled and not help_stopped:
            await human_help_manager.reset_for_message(message.channel)
        if questionnaire_already_done and not help_stopped:
            metadata["human_help_stopped"] = "1"
            save_ticket_metadata(message.channel.id, metadata)
            help_stopped = True

        next_question: str | None = None
        finished_questions = False

        is_ticket_owner = owner_id == str(message.author.id)
        if is_ticket_owner and message.content.strip() and questionnaire_enabled:
            if 0 <= current_index < len(questions):
                next_index = current_index + 1
                set_question_index(message.channel.id, next_index)
                if next_index < len(questions):
                    next_question = questions[next_index]
                else:
                    finished_questions = True

        if finished_questions:
            metadata["human_help_stopped"] = "1"
            save_ticket_metadata(message.channel.id, metadata)

        if next_question is not None:
            await message.channel.send(
                f"**Question {get_question_index(message.channel.id) + 1}/"
                f"{len(APPLICATION_QUESTIONS[questionnaire_key])}:** {next_question}"
            )
        elif finished_questions:
            staff_role = (
                discord.utils.get(message.guild.roles, name=application["staff_role"])
                if message.guild is not None
                else None
            )
            staff_notice = staff_role.mention if staff_role is not None else "staff"
            await message.channel.send(
                f"Thanks, your answers are complete. A staff member will be here shortly!"
            )

        if help_enabled and not help_stopped and not finished_questions:
            await human_help_manager.schedule(message.channel)


client.run(TOKEN)