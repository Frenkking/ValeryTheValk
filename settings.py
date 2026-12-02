import os

from dotenv import load_dotenv


load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
PANEL_STYLE = os.getenv("PANEL_STYLE", "buttons").strip().lower()
MAX_OPEN_TICKETS = max(1, int(os.getenv("MAX_OPEN_TICKETS", "1")))
DEFAULT_TICKET_CATEGORY_NAME = "Tickets"

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is missing from .env")
if PANEL_STYLE not in {"buttons", "dropdown"}:
    raise ValueError('PANEL_STYLE must be either "buttons" or "dropdown".')
