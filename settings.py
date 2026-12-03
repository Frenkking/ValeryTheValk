import os

from dotenv import load_dotenv


load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
MAX_OPEN_TICKETS = 3
DEFAULT_TICKET_CATEGORY_NAME = "Tickets"

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN is missing from .env")



