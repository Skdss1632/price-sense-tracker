"""
Database client module for Price Sense Tracker
Handles all database operations using SQLAlchemy ORM
"""
import os
from datetime import datetime, timedelta
from contextlib import contextmanager

from sqlalchemy import create_engine, Column, Integer, String, Text, DECIMAL, Boolean, DateTime, func
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import IntegrityError
from dotenv import load_dotenv

load_dotenv()

# Create declarative base
Base = declarative_base()


# SQLAlchemy Models
class ProductURL(Base):
    """Model for storing product URLs to be scraped"""
    __tablename__ = 'product_urls'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    product_url = Column(Text, nullable=False, unique=True)
    scraped = Column(Integer, default=0)
    
    def __repr__(self):
        return f"<ProductURL(id={self.id}, url={self.product_url[:50]}...)>"


class ProductDetails(Base):
    """Model for storing scraped product details"""
    __tablename__ = 'product_details'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.utcnow, server_default=func.current_timestamp())
    product_name = Column(Text)
    current_price = Column(DECIMAL(10, 2))
    discount_percentage = Column(String(50))
    rating = Column(String(50))
    product_url = Column(Text, nullable=False)
    deals_expired = Column(Boolean, default=False)
    deal_posted = Column(Boolean, default=False)
    
    def __repr__(self):
        return f"<ProductDetails(id={self.id}, name={self.product_name}, price={self.current_price})>"


class DatabaseClient:
    """
    Database client for managing MySQL connections and operations
    Uses SQLAlchemy ORM with connection pooling
    """
    
    def __init__(self):
        """Initialize database client with environment configuration"""
        self.host = os.getenv("MYSQL_HOST")
        self.user = os.getenv("MYSQL_USER")
        self.password = os.getenv("MYSQL_PASSWORD")
        self.database = os.getenv("MYSQL_DB")
        self.store_id = os.getenv("STORE_ID")
        
        # Create SQLAlchemy engine with connection pooling
        self.engine = create_engine(
            f"mysql+pymysql://{self.user}:{self.password}@{self.host}/{self.database}",
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,  # Verify connections before using
            echo=False  # Set to True for SQL query logging
        )
        
        # Create session factory
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
    
    @contextmanager
    def get_session(self):
        """Context manager for database sessions with automatic commit/rollback"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def ensure_database(self):
        """Create database if it doesn't exist"""
        try:
            # Connect without specifying database
            temp_engine = create_engine(
                f"mysql+pymysql://{self.user}:{self.password}@{self.host}",
                isolation_level="AUTOCOMMIT"
            )
            with temp_engine.connect() as conn:
                conn.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            temp_engine.dispose()
        except Exception as e:
            print(f"Error creating database: {e}")
    
    def init_db(self):
        """Initialize database and create all tables"""
        self.ensure_database()
        # Create all tables defined in Base
        Base.metadata.create_all(bind=self.engine)
        print("Database initialized successfully!")
    
    def drop_database(self):
        """Drop the entire database - USE WITH CAUTION"""
        try:
            temp_engine = create_engine(
                f"mysql+pymysql://{self.user}:{self.password}@{self.host}",
                isolation_level="AUTOCOMMIT"
            )
            with temp_engine.connect() as conn:
                conn.execute(f"DROP DATABASE IF EXISTS {self.database}")
                print(f"Database '{self.database}' dropped successfully!")
            temp_engine.dispose()
        except Exception as e:
            print(f"Error dropping database: {e}")
    
    def drop_table(self, table_name):
        """Drop a specific table - USE WITH CAUTION"""
        try:
            with self.get_session() as session:
                session.execute(f"DROP TABLE IF EXISTS {table_name}")
                print(f"Table '{table_name}' dropped successfully!")
        except Exception as e:
            print(f"Error dropping table '{table_name}': {e}")
    
    def insert_product_urls(self, urls):
        """Insert product URLs, ignoring duplicates"""
        if not urls:
            return
        
        try:
            with self.get_session() as session:
                for url in urls:
                    try:
                        # Check if URL already exists
                        existing = session.query(ProductURL).filter_by(product_url=url).first()
                        if not existing:
                            product_url = ProductURL(product_url=url)
                            session.add(product_url)
                    except IntegrityError:
                        # Handle duplicate key errors
                        session.rollback()
                        continue
                session.commit()
                print(f"Inserted {len(urls)} product URLs successfully!")
        except Exception as e:
            print(f"Error inserting product URLs: {e}")
    
    def delete_row_by_id(self, product_id):
        """Delete a product detail row by ID"""
        try:
            with self.get_session() as session:
                product = session.query(ProductDetails).filter_by(id=product_id).first()
                if product:
                    session.delete(product)
                    session.commit()
                    print(f"Deleted product with ID {product_id}")
                else:
                    print(f"No product found with ID {product_id}")
        except Exception as e:
            print(f"Error deleting row id {product_id}: {e}")
    
    def get_product_by_id(self, url_id):
        """Get product details by ID"""
        try:
            with self.get_session() as session:
                product = session.query(ProductDetails).filter_by(id=url_id).first()
                if product:
                    return {
                        'id': product.id,
                        'product_url': product.product_url,
                        'current_price': float(product.current_price) if product.current_price else None,
                        'discount_percentage': product.discount_percentage,
                        'rating': product.rating
                    }
                return None
        except Exception as e:
            print(f"Error getting product by ID {url_id}: {e}")
            return None
    
    def was_product_posted_recently(self, product_url, days=30):
        """Check if a product was posted within the last N days"""
        try:
            with self.get_session() as session:
                cutoff_date = datetime.utcnow() - timedelta(days=days)
                product = session.query(ProductDetails).filter(
                    ProductDetails.product_url == product_url,
                    ProductDetails.timestamp >= cutoff_date
                ).first()
                return product is not None
        except Exception as e:
            print(f"Error checking recent posts for product: {e}")
            return False
    
    def get_all_product_urls(self, scraped=None):
        """Get all product URLs, optionally filtered by scraped status"""
        try:
            with self.get_session() as session:
                query = session.query(ProductURL)
                if scraped is not None:
                    query = query.filter_by(scraped=scraped)
                products = query.all()
                return [{'id': p.id, 'product_url': p.product_url, 'scraped': p.scraped} for p in products]
        except Exception as e:
            print(f"Error getting product URLs: {e}")
            return []
    
    def update_scraped_status(self, url_id, status=1):
        """Update the scraped status of a product URL"""
        try:
            with self.get_session() as session:
                product = session.query(ProductURL).filter_by(id=url_id).first()
                if product:
                    product.scraped = status
                    session.commit()
        except Exception as e:
            print(f"Error updating scraped status: {e}")
    
    def insert_product_details(self, product_data):
        """Insert product details and return the new product ID"""
        try:
            with self.get_session() as session:
                product = ProductDetails(**product_data)
                session.add(product)
                session.commit()
                return product.id
        except Exception as e:
            print(f"Error inserting product details: {e}")
            return None
