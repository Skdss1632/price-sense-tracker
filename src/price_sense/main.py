"""
Main entry point for Price Sense Tracker
Coordinates the scraping workflow and database operations
"""
import logging
from typing import List

from price_sense.database import DatabaseClient
from price_sense.scrapers.amazon_scraper import make_driver, scroll_n_get_product_urls, scrape_product_details
from price_sense.config.settings import DEAL_TYPE

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('price_sense.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def main():
    """
    Main execution function
    Initializes database, collects product URLs, and optionally scrapes details
    """
    logger.info("Starting Price Sense Tracker...")
    
    # Initialize database client
    db_client = DatabaseClient()
    db_client.init_db()
    logger.info("Database initialized")
    
    # Create browser driver
    driver, wait = make_driver()
    logger.info("Browser driver created")
    
    try:
        # Navigate to Amazon
        driver.get("https://www.amazon.in/")
        logger.info("Navigated to Amazon India")
        
        # Collect product URLs
        collected_urls: List[str] = scroll_n_get_product_urls(driver, wait, DEAL_TYPE)
        logger.info(f"Total URLs collected: {len(collected_urls)}")
        
        # Insert URLs into database
        db_client.insert_product_urls(collected_urls)
        logger.info("URLs inserted into database")
        
        # Optionally scrape product details
        # Uncomment the line below to enable detailed scraping
        # scrape_product_details(db_client)
        
    except Exception as e:
        logger.error(f"Error during execution: {e}", exc_info=True)
    finally:
        driver.quit()
        logger.info("Browser closed")
    
    logger.info("Price Sense Tracker completed")


if __name__ == "__main__":
    main()
