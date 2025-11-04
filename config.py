"""
Configuration management for the job scraper.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration class for scraper settings"""
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')  # Cost-effective option
    
    # Scraper Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    REQUESTS_PER_MINUTE = int(os.getenv('REQUESTS_PER_MINUTE', '10'))
    
    # Directory Configuration
    OUTPUT_DIR = Path(os.getenv('OUTPUT_DIR', 'output'))
    CACHE_DIR = Path(os.getenv('CACHE_DIR', 'cache'))
    LOGS_DIR = Path(os.getenv('LOGS_DIR', 'logs'))
    
    # Browser Configuration
    HEADLESS = os.getenv('HEADLESS', 'true').lower() == 'true'
    BROWSER_TIMEOUT = int(os.getenv('BROWSER_TIMEOUT', '30000'))  # milliseconds
    
    # Proxy Configuration (optional)
    PROXY_URL = os.getenv('PROXY_URL', None)
    
    # Retry Configuration
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    RETRY_MIN_WAIT = int(os.getenv('RETRY_MIN_WAIT', '4'))  # seconds
    RETRY_MAX_WAIT = int(os.getenv('RETRY_MAX_WAIT', '10'))  # seconds
    
    @classmethod
    def create_directories(cls):
        """Create necessary directories if they don't exist"""
        cls.OUTPUT_DIR.mkdir(exist_ok=True)
        cls.CACHE_DIR.mkdir(exist_ok=True)
        cls.LOGS_DIR.mkdir(exist_ok=True)
    
    @classmethod
    def validate(cls):
        """Validate configuration"""
        if not cls.OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY not set. Please set it in .env file or environment variables."
            )
        
        cls.create_directories()


# Create an instance for easy access
config = Config()

