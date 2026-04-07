"""
API Keys Configuration for Real-Time Migration Demo
Free API keys and configuration for external data sources
"""

import os
from typing import Dict, Optional
from dataclasses import dataclass

@dataclass
class APIConfig:
    """API configuration structure"""
    name: str
    base_url: str
    api_key: Optional[str] = None
    rate_limit: int = 100  # requests per minute
    timeout: int = 30
    enabled: bool = True
    free_tier: bool = True
    description: str = ""

class APIKeyManager:
    """Manages API keys and configurations for external services"""
    
    def __init__(self):
        self.configs = self._load_api_configs()
    
    def _load_api_configs(self) -> Dict[str, APIConfig]:
        """Load API configurations from environment variables and defaults"""
        return {
            'openweathermap': APIConfig(
                name='OpenWeatherMap',
                base_url='https://api.openweathermap.org/data/2.5',
                api_key=os.getenv('OPENWEATHER_API_KEY', 'demo_key'),
                rate_limit=60,
                free_tier=True,
                description='Weather data - Free tier: 60 calls/minute'
            ),
            'coingecko': APIConfig(
                name='CoinGecko',
                base_url='https://api.coingecko.com/api/v3',
                api_key=None,  # No API key required
                rate_limit=50,
                free_tier=True,
                description='Cryptocurrency prices - Free tier: 50 calls/minute'
            ),
            'newsapi': APIConfig(
                name='NewsAPI',
                base_url='https://newsapi.org/v2',
                api_key=os.getenv('NEWS_API_KEY', 'demo_key'),
                rate_limit=1000,
                free_tier=True,
                description='News headlines - Free tier: 1000 calls/day'
            ),
            'alphavantage': APIConfig(
                name='Alpha Vantage',
                base_url='https://www.alphavantage.co/query',
                api_key=os.getenv('ALPHA_VANTAGE_API_KEY', 'demo_key'),
                rate_limit=5,
                free_tier=True,
                description='Stock market data - Free tier: 5 calls/minute'
            ),
            'randomuser': APIConfig(
                name='Random User Generator',
                base_url='https://randomuser.me/api',
                api_key=None,  # No API key required
                rate_limit=1000,
                free_tier=True,
                description='Random user data - Free tier: 1000 calls/minute'
            ),
            'jsonplaceholder': APIConfig(
                name='JSONPlaceholder',
                base_url='https://jsonplaceholder.typicode.com',
                api_key=None,  # No API key required
                rate_limit=1000,
                free_tier=True,
                description='Fake JSON data - Free tier: Unlimited'
            ),
            'restcountries': APIConfig(
                name='REST Countries',
                base_url='https://restcountries.com/v3.1',
                api_key=None,  # No API key required
                rate_limit=1000,
                free_tier=True,
                description='Country data - Free tier: Unlimited'
            ),
            'catfacts': APIConfig(
                name='Cat Facts API',
                base_url='https://catfact.ninja',
                api_key=None,  # No API key required
                rate_limit=1000,
                free_tier=True,
                description='Random cat facts - Free tier: Unlimited'
            ),
            'quotegarden': APIConfig(
                name='Quote Garden',
                base_url='https://quotegarden.herokuapp.com/api/v3',
                api_key=None,  # No API key required
                rate_limit=1000,
                free_tier=True,
                description='Inspirational quotes - Free tier: Unlimited'
            ),
            'dogapi': APIConfig(
                name='Dog API',
                base_url='https://dog.ceo/api',
                api_key=None,  # No API key required
                rate_limit=1000,
                free_tier=True,
                description='Random dog images - Free tier: Unlimited'
            )
        }
    
    def get_config(self, service_name: str) -> Optional[APIConfig]:
        """Get API configuration for a specific service"""
        return self.configs.get(service_name)
    
    def get_all_configs(self) -> Dict[str, APIConfig]:
        """Get all API configurations"""
        return self.configs
    
    def is_api_key_configured(self, service_name: str) -> bool:
        """Check if API key is properly configured for a service"""
        config = self.get_config(service_name)
        if not config:
            return False
        
        if config.api_key is None:
            return True  # No API key required
        
        return config.api_key != 'demo_key' and config.api_key is not None
    
    def get_free_apis(self) -> Dict[str, APIConfig]:
        """Get all free APIs that don't require API keys"""
        return {
            name: config for name, config in self.configs.items()
            if config.free_tier and config.api_key is None
        }
    
    def get_configured_apis(self) -> Dict[str, APIConfig]:
        """Get all APIs with valid API keys"""
        return {
            name: config for name, config in self.configs.items()
            if self.is_api_key_configured(name)
        }
    
    def get_demo_apis(self) -> Dict[str, APIConfig]:
        """Get APIs that will use demo data (no real API key)"""
        return {
            name: config for name, config in self.configs.items()
            if config.api_key == 'demo_key'
        }

# Instructions for getting free API keys
API_KEY_INSTRUCTIONS = {
    'openweathermap': {
        'url': 'https://openweathermap.org/api',
        'steps': [
            '1. Go to https://openweathermap.org/api',
            '2. Click "Sign Up" to create a free account',
            '3. Verify your email address',
            '4. Go to "API Keys" section',
            '5. Copy your API key',
            '6. Set environment variable: OPENWEATHER_API_KEY=your_key_here'
        ],
        'free_tier': '60 calls/minute, 1,000,000 calls/month'
    },
    'newsapi': {
        'url': 'https://newsapi.org/register',
        'steps': [
            '1. Go to https://newsapi.org/register',
            '2. Create a free account',
            '3. Verify your email',
            '4. Go to "API Keys" section',
            '5. Copy your API key',
            '6. Set environment variable: NEWS_API_KEY=your_key_here'
        ],
        'free_tier': '1,000 calls/day'
    },
    'alphavantage': {
        'url': 'https://www.alphavantage.co/support/#api-key',
        'steps': [
            '1. Go to https://www.alphavantage.co/support/#api-key',
            '2. Enter your email address',
            '3. Click "GET FREE API KEY"',
            '4. Check your email for the API key',
            '5. Set environment variable: ALPHA_VANTAGE_API_KEY=your_key_here'
        ],
        'free_tier': '5 calls/minute, 500 calls/day'
    }
}

def print_api_setup_instructions():
    """Print instructions for setting up API keys"""
    print("\n" + "="*60)
    print("API KEY SETUP INSTRUCTIONS")
    print("="*60)
    print("\nTo use real data instead of demo data, get free API keys:")
    
    for service, instructions in API_KEY_INSTRUCTIONS.items():
        print(f"\n{instructions['url']}")
        print(f"Free Tier: {instructions['free_tier']}")
        for step in instructions['steps']:
            print(f"  {step}")
    
    print("\n" + "="*60)
    print("ENVIRONMENT VARIABLES")
    print("="*60)
    print("Create a .env file in your project root with:")
    print("OPENWEATHER_API_KEY=your_openweather_key")
    print("NEWS_API_KEY=your_news_key")
    print("ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key")
    print("\nOr set them in your system environment variables.")
    print("="*60)

# Global instance
api_key_manager = APIKeyManager()

if __name__ == "__main__":
    print_api_setup_instructions()
