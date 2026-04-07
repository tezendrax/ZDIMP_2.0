#!/usr/bin/env python3
"""
ZDIMP Real-Time Migration Demo
Comprehensive demonstration of real-time data migration with live API integration
"""

import asyncio
import json
import time
import logging
from datetime import datetime
from typing import Dict, Any

from core.real_time_migration_engine import RealTimeMigrationEngine
from config.api_keys import api_key_manager, print_api_setup_instructions

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RealTimeMigrationDemo:
    """Demo class for real-time migration system"""
    
    def __init__(self):
        self.migration_engine = None
        self.migration_id = None
        
    async def run_demo(self):
        """Run the complete real-time migration demo"""
        print("="*80)
        print("ZDIMP REAL-TIME MIGRATION DEMO")
        print("="*80)
        print("This demo shows real-time data migration using live APIs")
        print("No AWS account required - uses free APIs and local databases")
        print("="*80)
        
        # Show API status
        await self.show_api_status()
        
        # Initialize migration
        await self.initialize_migration()
        
        # Run migration with real-time updates
        await self.run_migration()
        
        # Show results
        await self.show_results()
        
        print("\n" + "="*80)
        print("DEMO COMPLETED SUCCESSFULLY!")
        print("="*80)
        print("Key Features Demonstrated:")
        print("✓ Real-time data migration")
        print("✓ Live API integration (Weather, Crypto, News, Stocks)")
        print("✓ Real-time progress monitoring")
        print("✓ System resource monitoring")
        print("✓ Database migration with actual data")
        print("✓ Error handling and recovery")
        print("="*80)
    
    async def show_api_status(self):
        """Show status of all configured APIs"""
        print("\n📡 API STATUS CHECK")
        print("-" * 40)
        
        free_apis = api_key_manager.get_free_apis()
        configured_apis = api_key_manager.get_configured_apis()
        demo_apis = api_key_manager.get_demo_apis()
        
        print(f"✅ Free APIs (No key required): {len(free_apis)}")
        for name, config in free_apis.items():
            print(f"   • {config.name}: {config.description}")
        
        print(f"\n🔑 Configured APIs: {len(configured_apis)}")
        for name, config in configured_apis.items():
            print(f"   • {config.name}: {config.description}")
        
        print(f"\n🎭 Demo APIs (Using demo data): {len(demo_apis)}")
        for name, config in demo_apis.items():
            print(f"   • {config.name}: {config.description}")
        
        if len(demo_apis) > 0:
            print(f"\n💡 Tip: Get free API keys for real data:")
            print("   Run: python config/api_keys.py")
    
    async def initialize_migration(self):
        """Initialize a new migration"""
        print("\n🚀 INITIALIZING MIGRATION")
        print("-" * 40)
        
        # Create migration engine
        self.migration_id = f"demo_{int(time.time())}"
        self.migration_engine = RealTimeMigrationEngine(self.migration_id)
        
        print(f"Migration ID: {self.migration_id}")
        print("Initializing databases with real data...")
        
        # Initialize databases
        await self.migration_engine.initialize_databases()
        
        print("✅ Databases initialized successfully")
        print(f"   Source records: {self.migration_engine.total_records}")
        print("   Target database: Ready for migration")
    
    async def run_migration(self):
        """Run the migration with real-time updates"""
        print("\n🔄 RUNNING REAL-TIME MIGRATION")
        print("-" * 40)
        print("Starting migration with live data streaming...")
        print("Press Ctrl+C to stop early")
        
        try:
            start_time = time.time()
            update_count = 0
            
            async for metrics in self.migration_engine.start_migration():
                update_count += 1
                
                # Display progress
                self.display_progress(metrics, update_count)
                
                # Show live data samples
                if update_count % 3 == 0:  # Every 3rd update
                    self.display_live_data(metrics)
                
                # Check if completed
                if metrics.status == "completed":
                    break
                
                # Small delay for readability
                await asyncio.sleep(1)
            
            elapsed_time = time.time() - start_time
            print(f"\n✅ Migration completed in {elapsed_time:.1f} seconds")
            
        except KeyboardInterrupt:
            print("\n⏹️  Migration stopped by user")
            self.migration_engine.stop_migration()
        except Exception as e:
            print(f"\n❌ Migration error: {e}")
    
    def display_progress(self, metrics, update_count):
        """Display migration progress"""
        # Clear line and show progress
        print(f"\r🔄 Progress: {metrics.progress_percentage:.1f}% | "
              f"Records: {metrics.target_records}/{metrics.source_records} | "
              f"Speed: {metrics.records_per_second:.1f}/s | "
              f"CPU: {metrics.cpu_usage:.1f}% | "
              f"Memory: {metrics.memory_usage:.1f}%", end="", flush=True)
    
    def display_live_data(self, metrics):
        """Display live data from APIs"""
        print(f"\n\n📊 LIVE DATA SAMPLE (Update #{int(time.time()) % 1000})")
        print("-" * 50)
        
        # Weather data
        if metrics.weather_data:
            weather = metrics.weather_data
            print(f"🌤️  Weather: {weather['city']} - {weather['temperature']}°C, {weather['description']}")
        
        # Crypto data
        if metrics.crypto_data and 'bitcoin' in metrics.crypto_data:
            btc = metrics.crypto_data['bitcoin']
            print(f"₿  Bitcoin: ${btc['usd']:,.2f} ({btc['usd_24h_change']:+.2f}%)")
        
        # News data
        if metrics.news_data and len(metrics.news_data) > 0:
            news = metrics.news_data[0]
            print(f"📰 News: {news['title'][:60]}...")
        
        # Stock data
        if metrics.stock_data and 'AAPL' in metrics.stock_data:
            aapl = metrics.stock_data['AAPL']
            print(f"📈 Apple: ${aapl['price']:.2f} ({aapl['change_percent']})")
        
        # API response times
        if metrics.api_response_times:
            print(f"⚡ API Response Times: {json.dumps(metrics.api_response_times, indent=2)}")
    
    async def show_results(self):
        """Show migration results"""
        print("\n📈 MIGRATION RESULTS")
        print("-" * 40)
        
        if self.migration_engine:
            print(f"Migration ID: {self.migration_id}")
            print(f"Total Records: {self.migration_engine.total_records}")
            print(f"Migrated Records: {self.migration_engine.migrated_records}")
            print(f"Success Rate: {(self.migration_engine.migrated_records / self.migration_engine.total_records * 100):.1f}%")
            
            # Show database contents
            await self.show_database_contents()
    
    async def show_database_contents(self):
        """Show contents of migrated databases"""
        print("\n🗄️  DATABASE CONTENTS")
        print("-" * 40)
        
        try:
            import sqlite3
            
            # Source database
            source_conn = sqlite3.connect('demo_source.db')
            source_cursor = source_conn.cursor()
            
            # Target database
            target_conn = sqlite3.connect('demo_target.db')
            target_cursor = target_conn.cursor()
            
            tables = ['users', 'weather_data', 'crypto_data', 'news_data', 'stock_data']
            
            for table in tables:
                source_cursor.execute(f'SELECT COUNT(*) FROM {table}')
                source_count = source_cursor.fetchone()[0]
                
                target_cursor.execute(f'SELECT COUNT(*) FROM {table}')
                target_count = target_cursor.fetchone()[0]
                
                print(f"📋 {table}: {target_count}/{source_count} records migrated")
            
            source_conn.close()
            target_conn.close()
            
        except Exception as e:
            print(f"Error showing database contents: {e}")

async def main():
    """Main demo function"""
    demo = RealTimeMigrationDemo()
    await demo.run_demo()

if __name__ == "__main__":
    print("Starting ZDIMP Real-Time Migration Demo...")
    print("This demo will show real-time data migration with live APIs")
    print("No AWS account required - uses free APIs and local databases")
    print("\nPress Ctrl+C to stop at any time")
    print("\n" + "="*80)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nDemo stopped by user")
    except Exception as e:
        print(f"\nDemo error: {e}")
        logger.error(f"Demo error: {e}")
