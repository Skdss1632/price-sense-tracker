import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import pooling, Error
from contextlib import contextmanager
load_dotenv()

class DatabaseClient:
    def __init__(self):
        self.host = os.getenv("MYSQL_HOST")
        self.user = os.getenv("MYSQL_USER")
        self.password = os.getenv("MYSQL_PASSWORD")
        self.database = os.getenv("MYSQL_DB")
        self.store_id = os.getenv("STORE_ID")

        self.pool = pooling.MySQLConnectionPool(
            pool_name="mypool",
            pool_size=5,
            host=self.host,
            user=self.user,
            password=self.password,
            database=self.database,
            autocommit=True
        )

    @contextmanager
    def get_cursor(self):
        conn = self.pool.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            yield cursor, conn
        finally:
            cursor.close()
            conn.close()

    def ensure_database(self):
        # Connect without DB since it may not exist yet
        try:
            temp_conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                autocommit=True
            )
            cur = temp_conn.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
        except Error as e:
            print(f"Error creating database: {e}")
        finally:
            cur.close()
            temp_conn.close()

    def init_db(self):
        self.ensure_database()
        with self.get_cursor() as (cur, conn):
            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_urls (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    product_url TEXT NOT NULL,
                    scraped MEDIUMINT DEFAULT 0,
                    UNIQUE KEY (product_url(255))
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS product_details (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    product_name TEXT,
                    current_price DECIMAL(10,2),
                    discount_percentage VARCHAR(50),
                    rating VARCHAR(50),
                    product_url TEXT NOT NULL,
                    deals_expired BOOLEAN DEFAULT FALSE,
                    deal_posted BOOLEAN DEFAULT FALSE
                )
            """)

    def drop_database(self):
        try:
            with mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                autocommit=True
            ) as conn:
                with conn.cursor() as cur:
                    cur.execute(f"DROP DATABASE IF EXISTS {self.database}")
                    print(f"Database '{self.database}' dropped successfully!")
        except Error as e:
            print(f"Error dropping database: {e}")

    def drop_table(self, table_name):
        try:
            with self.get_cursor() as (cur, conn):
                cur.execute(f"DROP TABLE IF EXISTS {table_name}")
                print(f"Table '{table_name}' dropped successfully!")
        except Error as e:
            print(f"Error dropping table '{table_name}': {e}")

    def insert_product_urls(self, urls):
        if not urls:
            return
        try:
            with self.get_cursor() as (cur, conn):
                for url in urls:
                    try:
                        cur.execute("INSERT IGNORE INTO product_urls (product_url) VALUES (%s)", (url,))
                    except mysql.connector.IntegrityError:
                        pass
                conn.commit()
        except Error as e:
            print(f"Error inserting product URLs: {e}")

    def delete_row_by_id(self, product_id):
        try:
            with self.get_cursor() as (cur, conn):
                cur.execute("DELETE FROM product_details WHERE id = %s", (product_id,))
                conn.commit()
        except Error as e:
            print(f"Error deleting row id {product_id}: {e}")

    def get_product_by_id(self, url_id):
        with self.get_cursor() as (cur, _):
            cur.execute(
                "SELECT id, product_url, current_price, discount_percentage, rating FROM product_details WHERE id = %s",
                (url_id,)
            )
            return cur.fetchone()

    def was_product_posted_recently(self, product_url, days=30):
        with self.get_cursor() as (cur, _):
            cur.execute(
                """
                SELECT 1 
                FROM product_details
                WHERE product_url = %s 
                  AND timestamp >= NOW() - INTERVAL %s DAY
                LIMIT 1
                """,
                (product_url, days)
            )
            return cur.fetchone() is not None

