import os
from dotenv import load_dotenv
load_dotenv()

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# Scraping
SCRAPE_MINUTES = int(os.getenv("SCRAPE_MINUTES", 0))
DEAL_TYPE = os.getenv("DEAL_TYPE", "TODAY_DEALS")
AFFILIATE_ID = os.getenv("AFFILIATE_ID")


if not BOT_TOKEN or not CHAT_ID:
    raise ValueError("BOT_TOKEN and CHAT_ID must be set")
