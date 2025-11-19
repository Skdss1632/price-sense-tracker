from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import re
import os
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
from db import *
import requests
import logging
from config import *


load_dotenv()
STORE_ID = os.getenv("STORE_ID")


def clean_amazon_url(url: str) -> str:
    """
    Extracts a clean Amazon product URL in the format:
    https://www.amazon.xx/dp/ASIN
    """
    # Regex to extract ASIN (10-character alphanumeric code)
    match = re.search(r"/([A-Z0-9]{10})(?:[/?]|$)", url)
    if not match:
        return url  # fallback if no ASIN found
    asin = match.group(1)

    # Get the base domain (amazon.in, amazon.com, etc.)
    parsed = urlparse(url)
    domain = parsed.netloc
    return f"https://{domain}/dp/{asin}"


def create_affiliate_url(url, tracking_id):
    if not tracking_id:
        return url
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}tag={tracking_id}"


def format_deal_message(product_name: str, url: str, discount, rating: float, price: float):
    return f"""
🔥 Lowest Price Alert 🔥
🛒 {product_name}
💰 Price: ₹{price} ({discount} OFF)
⭐ Rating: {rating}
🔗 [Grab Deal]({url})
"""

def send_telegram_message(message: str):
    if not BOT_TOKEN or not CHAT_ID:
        logging.warning("BOT_TOKEN or CHAT_ID not set. Skipping message.")
        return
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": CHAT_ID, "text": message},
            timeout=10
        )
        if response.status_code == 200:
            logging.info("Telegram message sent successfully")
        else:
            logging.error(f"Failed to send Telegram message: {response.text}")
    except Exception as e:
        logging.error(f"Telegram send error: {e}")


def select_deal_type(driver, wait, deal_type: str):
    try:
        if deal_type == "TRENDING":
            trending_deals = driver.find_element(By.ID, "discount-bubble-trending-bubble")
            trending_deals.click()
        elif deal_type == "LIGHTNING":
            lightning_deals = driver.find_element(By.ID, "discount-bubble-deals-collection-lightning-deals")
            lightning_deals.click()
        elif deal_type == "ELECTRONICS":
            electronics_deals = driver.find_element(By.ID, "discount-bubble-deals-collection-electronics")
            electronics_deals.click()
        elif deal_type == "TODAY_DEALS":
            today_deals = wait.until(EC.presence_of_element_located((By.LINK_TEXT, "Today's Deals")))
            today_deals.click()
    except Exception as e:
        logging.error(f"Error selecting deal type: {e}")




