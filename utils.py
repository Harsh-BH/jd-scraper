"""
Utility functions for rate limiting, caching, and robots.txt checking.
"""

import asyncio
import hashlib
import json
import logging
import os
import urllib.robotparser
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict
from urllib.parse import urlparse
from config import config

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter to control request frequency"""
    
    def __init__(self, requests_per_minute: int = None):
        """
        Initialize rate limiter
        
        Args:
            requests_per_minute: Maximum requests per minute (uses config if not provided)
        """
        self.requests_per_minute = requests_per_minute or config.REQUESTS_PER_MINUTE
        self.requests = []
        logger.info(f"Rate limiter initialized: {self.requests_per_minute} requests/minute")
    
    async def wait_if_needed(self):
        """Wait if rate limit would be exceeded"""
        now = datetime.now()
        
        # Remove requests older than 1 minute
        self.requests = [r for r in self.requests if now - r < timedelta(minutes=1)]
        
        if len(self.requests) >= self.requests_per_minute:
            # Calculate how long to wait
            oldest_request = self.requests[0]
            time_since_oldest = (now - oldest_request).total_seconds()
            sleep_time = 60 - time_since_oldest
            
            if sleep_time > 0:
                logger.info(f"Rate limit reached. Waiting {sleep_time:.1f} seconds...")
                await asyncio.sleep(sleep_time)
        
        self.requests.append(datetime.now())


class CacheManager:
    """Cache manager for storing and retrieving scraped data"""
    
    def __init__(self, cache_dir: Path = None):
        """
        Initialize cache manager
        
        Args:
            cache_dir: Directory for cache files (uses config if not provided)
        """
        self.cache_dir = cache_dir or config.CACHE_DIR
        self.cache_dir.mkdir(exist_ok=True)
    
    def _get_cache_key(self, url: str) -> str:
        """
        Generate cache key from URL
        
        Args:
            url: URL to generate key for
            
        Returns:
            MD5 hash of URL
        """
        return hashlib.md5(url.encode()).hexdigest()
    
    def _get_cache_path(self, url: str) -> Path:
        """
        Get cache file path for URL
        
        Args:
            url: URL to get cache path for
            
        Returns:
            Path to cache file
        """
        cache_key = self._get_cache_key(url)
        return self.cache_dir / f"{cache_key}.json"
    
    def get(self, url: str, max_age_hours: int = 24) -> Optional[Dict]:
        """
        Retrieve cached data for URL
        
        Args:
            url: URL to retrieve cache for
            max_age_hours: Maximum age of cache in hours
            
        Returns:
            Cached data dictionary or None if not found/expired
        """
        cache_path = self._get_cache_path(url)
        
        if not cache_path.exists():
            return None
        
        # Check cache age
        cache_age = datetime.now() - datetime.fromtimestamp(cache_path.stat().st_mtime)
        if cache_age > timedelta(hours=max_age_hours):
            logger.info(f"Cache expired for {url}")
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"Cache hit for {url}")
                return data
        except Exception as e:
            logger.warning(f"Error reading cache for {url}: {e}")
            return None
    
    def set(self, url: str, data: Dict):
        """
        Store data in cache
        
        Args:
            url: URL to cache data for
            data: Data to cache
        """
        cache_path = self._get_cache_path(url)
        
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                logger.info(f"Cached data for {url}")
        except Exception as e:
            logger.warning(f"Error writing cache for {url}: {e}")
    
    def clear(self):
        """Clear all cached data"""
        for cache_file in self.cache_dir.glob("*.json"):
            cache_file.unlink()
        logger.info("Cache cleared")


class RobotsTxtChecker:
    """Check robots.txt compliance"""
    
    def __init__(self):
        self.parsers = {}  # Cache parsers by domain
    
    def can_fetch(self, url: str, user_agent: str = "*") -> bool:
        """
        Check if URL can be fetched according to robots.txt
        
        Args:
            url: URL to check
            user_agent: User agent string
            
        Returns:
            True if fetching is allowed
        """
        try:
            parsed = urlparse(url)
            domain = f"{parsed.scheme}://{parsed.netloc}"
            
            # Get or create parser for this domain
            if domain not in self.parsers:
                rp = urllib.robotparser.RobotFileParser()
                rp.set_url(f"{domain}/robots.txt")
                try:
                    rp.read()
                    self.parsers[domain] = rp
                except Exception as e:
                    logger.warning(f"Could not read robots.txt for {domain}: {e}")
                    # If we can't read robots.txt, assume it's allowed
                    return True
            
            can_fetch = self.parsers[domain].can_fetch(user_agent, url)
            
            if not can_fetch:
                logger.warning(f"Fetching {url} is disallowed by robots.txt")
            
            return can_fetch
            
        except Exception as e:
            logger.warning(f"Error checking robots.txt for {url}: {e}")
            # On error, assume it's allowed to avoid blocking legitimate requests
            return True


def setup_logging(log_level: str = None):
    """
    Set up logging configuration
    
    Args:
        log_level: Logging level (uses config if not provided)
    """
    log_level = log_level or config.LOG_LEVEL
    config.LOGS_DIR.mkdir(exist_ok=True)
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )
    
    # File handler (detailed logs)
    log_file = config.LOGS_DIR / f"scraper_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    
    # Console handler (simpler logs)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_handler.setFormatter(simple_formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    logger.info(f"Logging configured: {log_file}")

