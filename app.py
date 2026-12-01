import asyncio

import discord
from discord import app_commands

from applications import PANELS, all_applications, get_application, get_panel
from human_help import HumanHelpManager, HumanHelpView
from questions import APPLICATION_QUESTIONS
from settings import TOKEN
from ticket_state import ensure_ticket_state, get_question_index, set_question_index
from ticketing import read_ticket_metadata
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
message_locks: dict[int, asyncio.Lock] = {}


@client.tree.command(name="ping", description="Check if the bot is online")
async def ping(interaction: discord.Interaction) -> None:
    await interaction.response.send_message("Pong!")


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

    embed = discord.Embed(
        title=selected_panel["label"],
        description="Choose an option below to open a private ticket.",
        color=discord.Color.blurple(),
    )
    await interaction.response.send_message(
        embed=embed,
        view=TicketPanelView(
            selected_panel["applications"],
            selected_panel["panel_style"],
            human_help_manager,
        ),
    )


@client.event
async def on_ready() -> None:
    for guild in client.guilds:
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
        metadata = read_ticket_metadata(message.channel.topic)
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
        if help_enabled:
            await human_help_manager.reset_for_message(message.channel)

        next_question: str | None = None
        finished_questions = False

        is_ticket_owner = owner_id == str(message.author.id)
        if is_ticket_owner and message.content.strip():
            questions = APPLICATION_QUESTIONS.get(application_key, [])
            current_index = get_question_index(
                message.channel.id, default=old_question_index
            )

            if 0 <= current_index < len(questions):
                next_index = current_index + 1
                set_question_index(message.channel.id, next_index)
                if next_index < len(questions):
                    next_question = questions[next_index]
                else:
                    finished_questions = True

        if next_question is not None:
            await message.channel.send(
                f"**Question {get_question_index(message.channel.id) + 1}/"
                f"{len(APPLICATION_QUESTIONS[application_key])}:** {next_question}"
            )
        elif finished_questions:
            staff_role = (
                discord.utils.get(message.guild.roles, name=application["staff_role"])
                if message.guild is not None
                else None
            )
            staff_notice = staff_role.mention if staff_role is not None else "staff"
            await message.channel.send(
                f"Thanks, your answers are complete. {staff_notice} can review your application."
            )

        if help_enabled:
            await human_help_manager.schedule(message.channel)


client.run(TOKEN)
