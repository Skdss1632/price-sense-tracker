from db import *
import schedule
from utility import *
from config import *
from scraper import *
from typing import List


def main():
    db_client = DatabaseClient()
    db_client.init_db()
    driver, wait = make_driver()

    driver.get("https://www.amazon.in/")
    collected_urls: List[str] = scroll_n_get_product_urls(driver, wait, DEAL_TYPE)
    print("Total URLs collected:", len(collected_urls))

    db_client.insert_product_urls(collected_urls)
    # scrape_product_details(db_client)

if __name__ == "__main__":
    main()
