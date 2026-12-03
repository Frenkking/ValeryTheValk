# ValeryTheValk Discord Bot

A Python Discord bot for private application, support, and giveaway tickets.

## Quick start (Windows)

1. Open PowerShell in the project folder.
2. Create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install the packages:

```powershell
python -m pip install discord.py python-dotenv
```

4. Create a `.env` file in the project folder and add your bot token:

```env
DISCORD_TOKEN=your-bot-token
```

Keep `.env` private. It is ignored by Git.

5. In the Discord Developer Portal, enable the **Message Content Intent** for the bot.
6. Invite the bot with the `bot` and `applications.commands` scopes. It needs permission to manage channels, view and send messages, read message history, embed links, and attach files.
7. Start the bot:

```powershell
python app.py
```

Slash commands sync when the bot starts. Restart the bot after code or configuration changes.

## Commands

- `/ping` — replies with Pong and Discord gateway latency in milliseconds.
- `/ticket-panel` — administrators can post a configured panel in the current channel.
- `/reminder` — formats the supplied duration as `DD:HH:MM`. Provide at least one of days, hours, or minutes. This command formats a duration; it does not schedule a notification.

## Configure ticket panels

Edit the `PANELS` list in `applications.py`. Each panel has its own display and ticket settings:

- `label` — panel title and the name shown in `/ticket-panel`.
- `description` — text displayed in the panel.
- `embed_color` — hex color such as `#FFD700`.
- `panel_style` — `buttons` or `dropdown`.
- `button_style` — Discord preset: `primary`, `secondary`, `success`, or `danger`.
- `dropdown_placeholder` — prompt shown on dropdown panels.
- `ticket_category` — category used for all tickets from that panel. The bot creates it if it does not exist.
- `human_help_enabled` — enables the Human Help prompt for the panel; an application can override it.

Inside each panel's `applications` list, configure the ticket options:

- `label` — application name used in the ticket.
- `button_label` — optional separate label for the panel button or dropdown option.
- `staff_role` — exact server role name that can access the ticket.
- `ping_staff_on_create` — optional; set to `False` to prevent the staff role from being pinged in the opening message.
- `questionnaire_enabled` and `questionnaire_key` — control which questions are asked.
- `opening_images` — optional image paths sent when that ticket type is created.

Panel layout, labels, and colors are saved in new panel messages. After changing them, restart the bot and run `/ticket-panel` again; existing panel messages do not update automatically.

## Configure questions and messages

- `questions.py` — edit the question lists. The `questionnaire_key` in `applications.py` selects a list here.
- `ticket_messages.py` — edit the welcome message sent when a ticket opens. Entries are selected by application key; tickets without a matching entry use the fallback message in `ticketing.py`.

Applicants answer questions in the ticket chat, one message per question. Clicking **Human Help** notifies the configured staff role, stops the questionnaire, and stops further Human Help prompts. The Human Help prompt also stops after the final questionnaire answer.

## Giveaway images

Giveaway tickets send the configured images in order. Put them in `ticket_images/` with these exact names:

```text
giveaway1.png
giveaway2.png
giveaway3.png
```

Only the Giveaway application sends these images. The files need to be present in the project for the bot to attach them.

## Ticket behavior and stored data

- Ticket channels are named `ticket-XXXX`, with the number increasing for each new ticket.
- Each user can have up to `MAX_OPEN_TICKETS` open tickets; change the value in `settings.py`.
- Closing a ticket requires a confirmation. The ticket owner, the configured staff role, or an administrator can close it.
- `ticket_counter.sqlite3` stores the ticket number and ticket state. It is generated automatically and ignored by Git; keep it if you want to preserve the numbering and state.

## Project files

- `app.py` — bot startup, events, and persistent view setup.
- `commands.py` — slash command registration.
- `applications.py` — panel and application configuration.
- `ticketing.py`, `ticket_views.py`, `ticket_state.py` — ticket creation, UI, and saved ticket state.
- `human_help.py` — Human Help button and reminder behavior.
- `questions.py`, `ticket_messages.py` — questionnaire and opening messages.
- `settings.py` — bot token loading and the maximum open-ticket setting.


