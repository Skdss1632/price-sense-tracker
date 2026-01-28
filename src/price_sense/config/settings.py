"""
Configuration settings for Price Sense Tracker
Loads environment variables and validates required settings
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Telegram Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# Database Configuration
MYSQL_HOST = os.getenv("MYSQL_HOST")
MYSQL_USER = os.getenv("MYSQL_USER")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
MYSQL_DB = os.getenv("MYSQL_DB")
STORE_ID = os.getenv("STORE_ID")

# Scraping Configuration
SCRAPE_MINUTES = int(os.getenv("SCRAPE_MINUTES", 0))
DEAL_TYPE = os.getenv("DEAL_TYPE", "TODAY_DEALS")
AFFILIATE_ID = os.getenv("AFFILIATE_ID")

# Validation
if not BOT_TOKEN or not CHAT_ID:
    raise ValueError("BOT_TOKEN and CHAT_ID must be set in .env file")

if not all([MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB]):
    raise ValueError("All MySQL configuration variables must be set in .env file")
