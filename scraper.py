"""
Browser automation module for scraping job postings.
"""

import asyncio
import logging
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from config import config

logger = logging.getLogger(__name__)


class BrowserScraper:
    """Browser-based scraper using Playwright"""
    
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
    
    async def initialize(self):
        """Initialize browser and context"""
        playwright = await async_playwright().start()
        
        self.browser = await playwright.chromium.launch(
            headless=config.HEADLESS
        )
        
        # Configure browser context
        context_options = {
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'viewport': {'width': 1920, 'height': 1080},
            'java_script_enabled': True,
        }
        
        # Add proxy if configured
        if config.PROXY_URL:
            context_options['proxy'] = {'server': config.PROXY_URL}
        
        self.context = await self.browser.new_context(**context_options)
        
        logger.info("Browser initialized successfully")
    
    async def close(self):
        """Close browser and context"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        logger.info("Browser closed")
    
    async def scrape_url(self, url: str) -> str:
        """
        Scrape a job posting URL and return HTML content
        
        Args:
            url: Job posting URL to scrape
            
        Returns:
            HTML content as string
        """
        if not self.context:
            raise RuntimeError("Browser not initialized. Call initialize() first.")
        
        page = await self.context.new_page()
        
        try:
            logger.info(f"Navigating to: {url}")
            
            # Navigate to URL and wait for network to be idle
            await page.goto(url, wait_until='networkidle', timeout=config.BROWSER_TIMEOUT)
            
            # Additional wait for JavaScript content to load
            await page.wait_for_timeout(2000)
            
            # Get page content
            html_content = await page.content()
            
            logger.info(f"Successfully scraped {len(html_content)} bytes from {url}")
            
            return html_content
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            raise
        finally:
            await page.close()
    
    async def scrape_with_custom_selector(self, url: str, selector: str) -> str:
        """
        Scrape a URL and wait for a specific selector to be present
        
        Args:
            url: Job posting URL to scrape
            selector: CSS selector to wait for
            
        Returns:
            HTML content as string
        """
        if not self.context:
            raise RuntimeError("Browser not initialized. Call initialize() first.")
        
        page = await self.context.new_page()
        
        try:
            logger.info(f"Navigating to: {url}")
            
            # Navigate to URL
            await page.goto(url, wait_until='domcontentloaded', timeout=config.BROWSER_TIMEOUT)
            
            # Wait for specific selector
            await page.wait_for_selector(selector, timeout=10000)
            
            # Get page content
            html_content = await page.content()
            
            logger.info(f"Successfully scraped {len(html_content)} bytes from {url}")
            
            return html_content
            
        except Exception as e:
            logger.error(f"Error scraping {url} with selector {selector}: {str(e)}")
            raise
        finally:
            await page.close()


async def scrape_job_url(url: str) -> str:
    """
    Convenience function to scrape a single URL
    
    Args:
        url: Job posting URL to scrape
        
    Returns:
        HTML content as string
    """
    async with BrowserScraper() as scraper:
        return await scraper.scrape_url(url)

