"""
Amazon scraper module for Price Sense Tracker
Handles web scraping of Amazon product pages using Selenium
"""
import time
import random
import logging
from typing import List, Set, Optional

import undetected_chromedriver as uc
from fake_useragent import UserAgent
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, WebDriverException, ElementNotInteractableException,
    ElementClickInterceptedException, NoSuchElementException, StaleElementReferenceException
)
from selenium.webdriver.common.action_chains import ActionChains

from price_sense.utils.helpers import (
    select_deal_type, create_affiliate_url, 
    format_deal_message, send_telegram_message
)
from price_sense.config.settings import AFFILIATE_ID


def make_driver():
    """
    Create and configure an undetected Chrome WebDriver
    
    Returns:
        Tuple of (driver, wait) instances
    """
    options = uc.ChromeOptions()

    ua = UserAgent()
    user_agent = ua.random
    options.add_argument(f'user-agent={user_agent}')
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")

    driver = uc.Chrome(options=options)
    wait = WebDriverWait(driver, 15)
    time.sleep(10)

    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    js_patch = """
    Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
    Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
    """
    driver.execute_script(js_patch)

    return driver, wait


def collect_product_urls(products_widget, products_urls: Set[str]) -> None:
    """
    Collect and add product URLs to the set
    
    Args:
        products_widget: Selenium element containing product cards
        products_urls: Set to store collected URLs
    """
    try:
        product_cards = products_widget.find_elements(By.CSS_SELECTOR, '[data-testid="product-card"]')
    except (NoSuchElementException, StaleElementReferenceException) as e:
        logging.warning(f"Product cards not found or stale: {e}")
        return

    for card in product_cards:
        try:
            url = card.find_element(By.TAG_NAME, "a").get_attribute("href")
            if url:
                products_urls.add(url)
        except NoSuchElementException:
            logging.debug("Card missing link, skipping")
            continue


def get_product_detail(driver_or_element, by, locator, wait=None, numeric=False, index=None, split_index=None):
    """
    Extract product detail from page element
    
    Args:
        driver_or_element: WebDriver or WebElement to search within
        by: Selenium By locator type
        locator: Locator string
        wait: Optional WebDriverWait instance
        numeric: Whether to convert result to float
        index: Optional index for multiple elements
        split_index: Optional index for splitting text by '|'
        
    Returns:
        Extracted text or numeric value
    """
    try:
        if wait:
            element = wait.until(EC.presence_of_element_located((by, locator)))
        else:
            element = driver_or_element.find_element(by, locator)
        if index is not None:
            elements = element.find_elements(by, locator)
            element = elements[index] if index < len(elements) else None
        text = element.text.strip() if element else ""
        if split_index is not None and "|" in text:
            text = text.split("|")[split_index].strip()
        if numeric:
            # Clean text to convert to number, strip commas etc.
            text = text.replace(",", "").replace("₹", "").strip()
            try:
                return float(text)
            except ValueError:
                return 0.0
        return text
    except Exception:
        return ""


def scroll_n_get_product_urls(driver, wait, deal_type: str) -> List[str]:
    """
    Scroll through Amazon deals page and collect product URLs
    
    Args:
        driver: Selenium WebDriver instance
        wait: WebDriverWait instance
        deal_type: Type of deals to scrape
        
    Returns:
        List of collected product URLs
    """
    select_deal_type(driver, wait, deal_type)
    products_urls = set()
    body_ele = driver.find_element(By.TAG_NAME, "body")
    products_widget = wait_for_products_widget(wait)

    while True:
        spinner_visible = False
        load_more_visible = False

        # Check spinner presence (non-blocking)
        try:
            spinner = driver.find_element(By.XPATH, "//div[contains(@class, 'a-spinner')]")
            spinner_visible = spinner.is_displayed()
        except NoSuchElementException:
            spinner_visible = False

        # Check "load more" button presence
        load_more_visible = is_load_more_visible(driver)

        # If load more button visible, stop scrolling and return collected URLs
        if load_more_visible:
            logging.info("Load more button found — stopping scroll.")
            return list(products_urls)

        # If spinner visible, wait for it to disappear before doing anything
        if spinner_visible:
            try:
                wait.until(EC.invisibility_of_element_located((By.XPATH, "//div[contains(@class, 'a-spinner')]")))
                logging.debug("Spinner gone, resuming scroll.")
            except TimeoutException:
                logging.warning("Spinner did not disappear within timeout.")
                continue  # after spinner gone, next iteration will re-check

        # If neither spinner nor load more button visible → scroll down
        if not spinner_visible and not load_more_visible:
            perform_arrow_down(body_ele=body_ele)

        # Collect product URLs
        collect_product_urls(products_widget=products_widget, products_urls=products_urls)


def perform_arrow_down(body_ele) -> None:
    """
    Perform human-like scrolling using arrow keys
    
    Args:
        body_ele: Body element to send keys to
    """
    try:
        for _ in range(random.randint(3, 6)):
            body_ele.send_keys(Keys.ARROW_DOWN)
            time.sleep(random.uniform(3, 4))
    except Exception as e:
        logging.warning(f"Scrolling interrupted: {e}")
        pass  # not critical


def is_load_more_visible(driver) -> bool:
    """
    Check if the 'Load More' button is visible
    
    Args:
        driver: Selenium WebDriver instance
        
    Returns:
        True if button is visible, False otherwise
    """
    try:
        btn = driver.find_element(By.CSS_SELECTOR, '[data-testid="load-more-view-more-button"]')
        if btn:
            return True
    except NoSuchElementException:
        return False
    return False


def wait_for_products_widget(wait):
    """
    Wait until the product grid (widget) appears
    
    Args:
        wait: WebDriverWait instance
        
    Returns:
        Products widget element or None
    """
    try:
        return wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="virtuoso-item-list"]'))
        )
    except TimeoutException:
        logging.error("Products grid failed to load within timeout")
        return None


def scrape_product_details(db_client):
    """
    Scrape detailed product information from collected URLs
    
    Args:
        db_client: DatabaseClient instance for data operations
    """
    # Get unscraped URLs from database
    products = db_client.get_all_product_urls(scraped=0)
    
    if not products:
        print("No new URLs to scrape")
        return

    driver, wait = make_driver()
    
    for product in products:
        url_id = product['id']
        url = product['product_url']
        
        try:
            driver.get(url)
            time.sleep(random.uniform(2, 5))
        except WebDriverException:
            continue

        try:
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "a-button-text"))).click()
            time.sleep(random.uniform(1, 3))
        except (TimeoutException, ElementNotInteractableException, ElementClickInterceptedException):
            pass

        try:
            price_discount_widget = wait.until(
                EC.presence_of_element_located((By.ID, "corePriceDisplay_desktop_feature_div"))
            )
        except TimeoutException:
            continue

        product_name = get_product_detail(driver_or_element=driver, by=By.ID, locator="productTitle", wait=wait)
        if product_name in ["|", ","]:
            if product_name == "|":
                product_name = product_name.split("|")[0]
            else:
                product_name = product_name.split(",")[0]

        current_price = get_product_detail(
            driver_or_element=price_discount_widget, 
            by=By.CLASS_NAME,
            locator="a-price-whole", 
            numeric=True
        )
        discount_percentage = get_product_detail(
            driver_or_element=price_discount_widget, 
            by=By.TAG_NAME,
            locator="span", 
            index=1
        )
        rating = get_product_detail(
            driver_or_element=driver, 
            by=By.ID, 
            locator="acrPopover", 
            wait=wait, 
            numeric=True,
            split_index=0
        )

        affiliate_url = create_affiliate_url(url=url, tracking_id=AFFILIATE_ID)

        # Insert product details into database
        product_data = {
            'product_name': product_name,
            'current_price': current_price,
            'product_url': affiliate_url,
            'discount_percentage': discount_percentage,
            'rating': rating
        }
        db_client.insert_product_details(product_data)

        # Check if product was posted recently and send notification
        if db_client.was_product_posted_recently(product_url=url):
            stored_product = db_client.get_product_by_id(url_id)
            if stored_product:
                stored_price = stored_product['current_price']

                if current_price <= stored_price:
                    message = format_deal_message(
                        product_name=product_name,
                        url=affiliate_url,
                        discount=discount_percentage,
                        rating=rating,
                        price=current_price
                    )
                    send_telegram_message(message=message)
        else:
            message = format_deal_message(
                product_name=product_name,
                url=affiliate_url,
                discount=discount_percentage,
                rating=rating,
                price=current_price
            )
            send_telegram_message(message=message)
            db_client.delete_row_by_id(url_id)

        # Update scraped status
        db_client.update_scraped_status(url_id, status=1)

        # Random human-like scrolling occasionally
        if random.choice([True, False]):
            human_scroll(driver, wait, scrolls=random.randint(3, 6))

        time.sleep(random.uniform(3, 7))
    
    driver.quit()


def human_scroll(driver, wait, scrolls=5) -> None:
    """
    Perform human-like scrolling behavior
    
    Args:
        driver: Selenium WebDriver instance
        wait: WebDriverWait instance
        scrolls: Number of scroll actions to perform
    """
    body_ele = driver.find_element(By.TAG_NAME, "body")
    actions = ActionChains(driver)
    for _ in range(scrolls):
        actions.move_by_offset(random.randint(-5, 5), random.randint(10, 30)).perform()
        body_ele.send_keys(Keys.ARROW_DOWN)
        time.sleep(random.uniform(0.3, 0.7))
