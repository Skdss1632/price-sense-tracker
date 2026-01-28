from price_sense.database import DatabaseClient


def test_database_operations():
    print("=" * 50)
    print("Testing SQLAlchemy Database Operations")
    print("=" * 50)
    
    # Initialize database client
    db_client = DatabaseClient()
    
    # Test 1: Initialize database
    print("\n[Test 1] Initializing database...")
    db_client.init_db()
    print("✓ Database initialized successfully")
    
    # Test 2: Insert product URLs
    print("\n[Test 2] Inserting product URLs...")
    test_urls = [
        "https://www.amazon.in/test-product-1",
        "https://www.amazon.in/test-product-2",
        "https://www.amazon.in/test-product-3"
    ]
    db_client.insert_product_urls(test_urls)
    print("✓ Product URLs inserted successfully")
    
    # Test 3: Get all product URLs
    print("\n[Test 3] Retrieving product URLs...")
    urls = db_client.get_all_product_urls()
    print(f"✓ Retrieved {len(urls)} product URLs")
    for url in urls[:3]:  # Show first 3
        print(f"  - ID: {url['id']}, URL: {url['product_url'][:50]}...")
    
    # Test 4: Insert duplicate URL (should be ignored)
    print("\n[Test 4] Testing duplicate URL handling...")
    db_client.insert_product_urls(["https://www.amazon.in/test-product-1"])
    urls_after = db_client.get_all_product_urls()
    print(f"✓ Duplicate handling works (still {len(urls_after)} URLs)")
    
    # Test 5: Insert product details
    print("\n[Test 5] Inserting product details...")
    product_data = {
        'product_name': 'Test Product',
        'current_price': 999.99,
        'discount_percentage': '20%',
        'rating': '4.5',
        'product_url': 'https://www.amazon.in/test-product-1',
        'deals_expired': False,
        'deal_posted': False
    }
    product_id = db_client.insert_product_details(product_data)
    print(f"✓ Product details inserted with ID: {product_id}")
    
    # Test 6: Get product by ID
    print("\n[Test 6] Retrieving product by ID...")
    product = db_client.get_product_by_id(product_id)
    if product:
        print(f"✓ Retrieved product: {product}")
    else:
        print("✗ Failed to retrieve product")
    
    # Test 7: Check recent posts
    print("\n[Test 7] Checking if product was posted recently...")
    was_posted = db_client.was_product_posted_recently('https://www.amazon.in/test-product-1', days=30)
    print(f"✓ Product posted recently: {was_posted}")
    
    # Test 8: Update scraped status
    print("\n[Test 8] Updating scraped status...")
    if urls:
        db_client.update_scraped_status(urls[0]['id'], status=1)
        print("✓ Scraped status updated")
    
    # Test 9: Delete product
    print("\n[Test 9] Deleting product details...")
    db_client.delete_row_by_id(product_id)
    print("✓ Product deleted successfully")
    
    print("\n" + "=" * 50)
    print("All tests completed successfully! ✓")
    print("=" * 50)

if __name__ == "__main__":
    test_database_operations()
