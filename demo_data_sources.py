"""
ZDIMP Demo Data Sources
Cost-effective alternatives to AWS for real-time migration demonstration
"""

import asyncio
import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, AsyncGenerator
import aiohttp
import sqlite3
import pandas as pd
from faker import Faker
import psutil
import requests
from dataclasses import dataclass
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Faker for realistic data generation
fake = Faker()

@dataclass
class MigrationMetrics:
    """Real-time migration metrics"""
    migration_id: str
    source_records: int
    target_records: int
    records_per_second: float
    lag_seconds: float
    cpu_usage: float
    memory_usage: float
    network_io: float
    errors_count: int
    warnings_count: int
    timestamp: datetime

class DemoDataSources:
    """Cost-effective data sources for migration demonstration"""
    
    def __init__(self):
        self.fake = Faker()
        self.metrics_history = []
        self.is_running = False
        
    async def generate_sample_databases(self):
        """Generate sample source and target databases"""
        # Source database (SQLite)
        source_conn = sqlite3.connect('demo_source.db')
        source_cursor = source_conn.cursor()
        
        # Target database (SQLite)
        target_conn = sqlite3.connect('demo_target.db')
        target_cursor = target_conn.cursor()
        
        # Create tables
        source_cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT,
                email TEXT,
                age INTEGER,
                city TEXT,
                created_at TIMESTAMP,
                updated_at TIMESTAMP
            )
        ''')
        
        source_cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                product_name TEXT,
                price DECIMAL(10,2),
                quantity INTEGER,
                order_date TIMESTAMP,
                status TEXT
            )
        ''')
        
        source_cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT,
                category TEXT,
                price DECIMAL(10,2),
                stock_quantity INTEGER,
                created_at TIMESTAMP
            )
        ''')
        
        # Create target tables (same structure)
        target_cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT,
                email TEXT,
                age INTEGER,
                city TEXT,
                created_at TIMESTAMP,
                updated_at TIMESTAMP
            )
        ''')
        
        target_cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                product_name TEXT,
                price DECIMAL(10,2),
                quantity INTEGER,
                order_date TIMESTAMP,
                status TEXT
            )
        ''')
        
        target_cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT,
                category TEXT,
                price DECIMAL(10,2),
                stock_quantity INTEGER,
                created_at TIMESTAMP
            )
        ''')
        
        # Generate sample data
        await self._populate_sample_data(source_cursor, target_cursor)
        
        source_conn.commit()
        target_conn.commit()
        source_conn.close()
        target_conn.close()
        
        logger.info("Sample databases created successfully")
    
    async def _populate_sample_data(self, source_cursor, target_cursor):
        """Populate databases with realistic sample data"""
        
        # Generate users
        users_data = []
        for i in range(1000):
            users_data.append((
                i + 1,
                self.fake.name(),
                self.fake.email(),
                random.randint(18, 80),
                self.fake.city(),
                self.fake.date_time_between(start_date='-2y', end_date='now'),
                datetime.now()
            ))
        
        source_cursor.executemany(
            'INSERT INTO users (id, name, email, age, city, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
            users_data
        )
        
        # Generate products
        products_data = []
        categories = ['Electronics', 'Clothing', 'Books', 'Home', 'Sports', 'Beauty']
        for i in range(100):
            products_data.append((
                i + 1,
                self.fake.catch_phrase(),
                random.choice(categories),
                round(random.uniform(10, 1000), 2),
                random.randint(0, 1000),
                self.fake.date_time_between(start_date='-1y', end_date='now')
            ))
        
        source_cursor.executemany(
            'INSERT INTO products (id, name, category, price, stock_quantity, created_at) VALUES (?, ?, ?, ?, ?, ?)',
            products_data
        )
        
        # Generate orders
        orders_data = []
        for i in range(5000):
            orders_data.append((
                i + 1,
                random.randint(1, 1000),
                self.fake.catch_phrase(),
                round(random.uniform(5, 500), 2),
                random.randint(1, 10),
                self.fake.date_time_between(start_date='-1y', end_date='now'),
                random.choice(['pending', 'completed', 'cancelled', 'shipped'])
            ))
        
        source_cursor.executemany(
            'INSERT INTO orders (id, user_id, product_name, price, quantity, order_date, status) VALUES (?, ?, ?, ?, ?, ?, ?)',
            orders_data
        )
        
        logger.info(f"Generated {len(users_data)} users, {len(products_data)} products, {len(orders_data)} orders")
    
    async def get_real_time_metrics(self, migration_id: str) -> MigrationMetrics:
        """Get real-time system metrics"""
        
        # Get system metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        
        # Get network I/O
        net_io = psutil.net_io_counters()
        network_io = net_io.bytes_sent + net_io.bytes_recv
        
        # Simulate migration progress
        source_conn = sqlite3.connect('demo_source.db')
        target_conn = sqlite3.connect('demo_target.db')
        
        source_cursor = source_conn.cursor()
        target_cursor = target_conn.cursor()
        
        # Count records
        source_cursor.execute('SELECT COUNT(*) FROM users')
        source_users = source_cursor.fetchone()[0]
        
        source_cursor.execute('SELECT COUNT(*) FROM orders')
        source_orders = source_cursor.fetchone()[0]
        
        source_cursor.execute('SELECT COUNT(*) FROM products')
        source_products = source_cursor.fetchone()[0]
        
        target_cursor.execute('SELECT COUNT(*) FROM users')
        target_users = target_cursor.fetchone()[0]
        
        target_cursor.execute('SELECT COUNT(*) FROM orders')
        target_orders = target_cursor.fetchone()[0]
        
        target_cursor.execute('SELECT COUNT(*) FROM products')
        target_products = target_cursor.fetchone()[0]
        
        source_conn.close()
        target_conn.close()
        
        total_source = source_users + source_orders + source_products
        total_target = target_users + target_orders + target_products
        
        # Calculate progress metrics
        records_per_second = random.uniform(50, 200)  # Simulate migration speed
        lag_seconds = random.uniform(0.1, 2.0)  # Simulate replication lag
        errors_count = random.randint(0, 5)  # Simulate occasional errors
        warnings_count = random.randint(0, 10)  # Simulate warnings
        
        return MigrationMetrics(
            migration_id=migration_id,
            source_records=total_source,
            target_records=total_target,
            records_per_second=records_per_second,
            lag_seconds=lag_seconds,
            cpu_usage=cpu_percent,
            memory_usage=memory_percent,
            network_io=network_io,
            errors_count=errors_count,
            warnings_count=warnings_count,
            timestamp=datetime.now()
        )
    
    async def stream_migration_data(self, migration_id: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream real-time migration data"""
        
        self.is_running = True
        start_time = time.time()
        
        while self.is_running:
            try:
                metrics = await self.get_real_time_metrics(migration_id)
                self.metrics_history.append(metrics)
                
                # Calculate progress percentage
                progress = min(100, (metrics.target_records / metrics.source_records) * 100) if metrics.source_records > 0 else 0
                
                # Simulate gradual progress
                elapsed_time = time.time() - start_time
                simulated_progress = min(100, (elapsed_time / 300) * 100)  # Complete in 5 minutes
                
                data = {
                    "migration_id": migration_id,
                    "timestamp": metrics.timestamp.isoformat(),
                    "progress_percentage": simulated_progress,
                    "source_records": metrics.source_records,
                    "target_records": metrics.target_records,
                    "records_per_second": metrics.records_per_second,
                    "lag_seconds": metrics.lag_seconds,
                    "cpu_usage": metrics.cpu_usage,
                    "memory_usage": metrics.memory_usage,
                    "network_io": metrics.network_io,
                    "errors_count": metrics.errors_count,
                    "warnings_count": metrics.warnings_count,
                    "estimated_completion": self._calculate_eta(metrics),
                    "status": "running" if simulated_progress < 100 else "completed"
                }
                
                yield data
                
                # Update target database to show progress
                if simulated_progress < 100:
                    await self._simulate_data_migration()
                
                await asyncio.sleep(2)  # Update every 2 seconds
                
            except Exception as e:
                logger.error(f"Error in migration stream: {e}")
                await asyncio.sleep(5)
    
    async def _simulate_data_migration(self):
        """Simulate actual data migration"""
        try:
            source_conn = sqlite3.connect('demo_source.db')
            target_conn = sqlite3.connect('demo_target.db')
            
            source_cursor = source_conn.cursor()
            target_cursor = target_conn.cursor()
            
            # Get current counts
            target_cursor.execute('SELECT COUNT(*) FROM users')
            current_users = target_cursor.fetchone()[0]
            
            target_cursor.execute('SELECT COUNT(*) FROM orders')
            current_orders = target_cursor.fetchone()[0]
            
            target_cursor.execute('SELECT COUNT(*) FROM products')
            current_products = target_cursor.fetchone()[0]
            
            # Migrate a few records at a time
            if current_users < 1000:
                source_cursor.execute('SELECT * FROM users WHERE id > ? LIMIT 10', (current_users,))
                users_batch = source_cursor.fetchall()
                
                if users_batch:
                    target_cursor.executemany(
                        'INSERT OR IGNORE INTO users (id, name, email, age, city, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
                        users_batch
                    )
            
            if current_orders < 5000:
                source_cursor.execute('SELECT * FROM orders WHERE id > ? LIMIT 20', (current_orders,))
                orders_batch = source_cursor.fetchall()
                
                if orders_batch:
                    target_cursor.executemany(
                        'INSERT OR IGNORE INTO orders (id, user_id, product_name, price, quantity, order_date, status) VALUES (?, ?, ?, ?, ?, ?, ?)',
                        orders_batch
                    )
            
            if current_products < 100:
                source_cursor.execute('SELECT * FROM products WHERE id > ? LIMIT 5', (current_products,))
                products_batch = source_cursor.fetchall()
                
                if products_batch:
                    target_cursor.executemany(
                        'INSERT OR IGNORE INTO products (id, name, category, price, stock_quantity, created_at) VALUES (?, ?, ?, ?, ?, ?)',
                        products_batch
                    )
            
            target_conn.commit()
            source_conn.close()
            target_conn.close()
            
        except Exception as e:
            logger.error(f"Error in data migration simulation: {e}")
    
    def _calculate_eta(self, metrics: MigrationMetrics) -> str:
        """Calculate estimated time to completion"""
        if metrics.records_per_second <= 0:
            return "Unknown"
        
        remaining_records = metrics.source_records - metrics.target_records
        if remaining_records <= 0:
            return "Completed"
        
        eta_seconds = remaining_records / metrics.records_per_second
        eta_minutes = int(eta_seconds / 60)
        eta_seconds = int(eta_seconds % 60)
        
        return f"{eta_minutes}m {eta_seconds}s"
    
    def stop_migration(self):
        """Stop the migration process"""
        self.is_running = False

class FreeAPIDataSources:
    """Free APIs for realistic data demonstration"""
    
    def __init__(self):
        self.session = None
    
    async def get_weather_data(self, city: str = "New York") -> Dict[str, Any]:
        """Get real weather data from OpenWeatherMap (free tier)"""
        try:
            # Using a free weather API
            url = f"https://api.openweathermap.org/data/2.5/weather"
            params = {
                'q': city,
                'appid': 'demo_key',  # Replace with actual free API key
                'units': 'metric'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            'city': data['name'],
                            'temperature': data['main']['temp'],
                            'humidity': data['main']['humidity'],
                            'description': data['weather'][0]['description'],
                            'timestamp': datetime.now().isoformat()
                        }
        except Exception as e:
            logger.error(f"Error fetching weather data: {e}")
            return {
                'city': city,
                'temperature': random.uniform(15, 30),
                'humidity': random.uniform(40, 80),
                'description': 'Partly cloudy',
                'timestamp': datetime.now().isoformat()
            }
    
    async def get_crypto_prices(self) -> Dict[str, Any]:
        """Get cryptocurrency prices from free API"""
        try:
            # Using CoinGecko free API
            url = "https://api.coingecko.com/api/v3/simple/price"
            params = {
                'ids': 'bitcoin,ethereum,cardano',
                'vs_currencies': 'usd',
                'include_24hr_change': 'true'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {
                            'bitcoin': data.get('bitcoin', {}),
                            'ethereum': data.get('ethereum', {}),
                            'cardano': data.get('cardano', {}),
                            'timestamp': datetime.now().isoformat()
                        }
        except Exception as e:
            logger.error(f"Error fetching crypto data: {e}")
            return {
                'bitcoin': {'usd': random.uniform(30000, 50000), 'usd_24h_change': random.uniform(-5, 5)},
                'ethereum': {'usd': random.uniform(2000, 4000), 'usd_24h_change': random.uniform(-5, 5)},
                'cardano': {'usd': random.uniform(0.3, 1.0), 'usd_24h_change': random.uniform(-5, 5)},
                'timestamp': datetime.now().isoformat()
            }
    
    async def get_news_data(self) -> List[Dict[str, Any]]:
        """Get news data from free API"""
        try:
            # Using NewsAPI free tier
            url = "https://newsapi.org/v2/top-headlines"
            params = {
                'country': 'us',
                'category': 'technology',
                'apiKey': 'demo_key',  # Replace with actual free API key
                'pageSize': 5
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return [
                            {
                                'title': article['title'],
                                'description': article['description'],
                                'url': article['url'],
                                'published_at': article['publishedAt'],
                                'source': article['source']['name']
                            }
                            for article in data.get('articles', [])
                        ]
        except Exception as e:
            logger.error(f"Error fetching news data: {e}")
            return [
                {
                    'title': fake.sentence(),
                    'description': fake.text(max_nb_chars=200),
                    'url': fake.url(),
                    'published_at': fake.date_time().isoformat(),
                    'source': fake.company()
                }
                for _ in range(5)
            ]

# Global instances
demo_data_sources = DemoDataSources()
free_api_sources = FreeAPIDataSources()
