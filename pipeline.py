"""
Complete scraping pipeline with retry logic and error handling.
"""

import asyncio
import logging
from typing import Dict, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, RetryError
from pydantic import ValidationError

from config import config
from models import JobPosting
from scraper import BrowserScraper
from html_parser import HTMLParser
from ai_extractor import AIExtractor
from storage import DataStorage
from utils import RateLimiter, CacheManager, RobotsTxtChecker

logger = logging.getLogger(__name__)


class ScrapingPipeline:
    """Complete scraping pipeline with all components"""
    
    def __init__(
        self,
        use_cache: bool = True,
        check_robots: bool = True,
        rate_limit: bool = True
    ):
        """
        Initialize scraping pipeline
        
        Args:
            use_cache: Whether to use caching
            check_robots: Whether to check robots.txt
            rate_limit: Whether to apply rate limiting
        """
        self.use_cache = use_cache
        self.check_robots = check_robots
        self.rate_limit = rate_limit
        
        # Initialize components
        self.html_parser = HTMLParser()
        self.ai_extractor = AIExtractor()
        self.storage = DataStorage()
        
        if use_cache:
            self.cache = CacheManager()
        
        if check_robots:
            self.robots_checker = RobotsTxtChecker()
        
        if rate_limit:
            self.rate_limiter = RateLimiter()
        
        logger.info("Scraping pipeline initialized")
    
    async def scrape_job(
        self,
        url: str,
        browser: Optional[BrowserScraper] = None,
        force_refresh: bool = False
    ) -> Optional[Dict]:
        """
        Scrape a single job posting
        
        Args:
            url: Job posting URL
            browser: Optional existing browser instance
            force_refresh: Force refresh even if cached
            
        Returns:
            Job data dictionary or None if failed
        """
        logger.info(f"Starting scrape for: {url}")
        
        # Check cache first
        if self.use_cache and not force_refresh:
            cached_data = self.cache.get(url)
            if cached_data:
                logger.info(f"Using cached data for {url}")
                return cached_data
        
        # Check robots.txt
        if self.check_robots and not self.robots_checker.can_fetch(url):
            logger.warning(f"Scraping disallowed by robots.txt: {url}")
            return None
        
        # Apply rate limiting
        if self.rate_limit:
            await self.rate_limiter.wait_if_needed()
        
        try:
            # Scrape with retry logic
            job_data = await self._scrape_with_retry(url, browser)
            
            # Cache the result
            if self.use_cache and job_data:
                self.cache.set(url, job_data)
            
            return job_data
            
        except Exception as e:
            logger.error(f"Failed to scrape {url}: {str(e)}")
            return None
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        reraise=True
    )
    async def _scrape_with_retry(
        self,
        url: str,
        browser: Optional[BrowserScraper] = None
    ) -> Dict:
        """
        Scrape with automatic retries
        
        Args:
            url: Job posting URL
            browser: Optional existing browser instance
            
        Returns:
            Job data dictionary
        """
        # Determine if we need to create our own browser
        own_browser = browser is None
        
        try:
            if own_browser:
                browser = BrowserScraper()
                await browser.initialize()
            
            # Step 1: Scrape HTML
            html_content = await browser.scrape_url(url)
            
            # Step 2: Detect job board
            job_board = self.html_parser.detect_job_board(url)
            logger.info(f"Detected job board: {job_board}")
            
            # Step 3: Clean HTML
            cleaned_text = self.html_parser.clean_html(html_content, url)
            
            # Step 4: Extract with AI
            job_data = self.ai_extractor.extract_job_data(cleaned_text, url, job_board)
            
            # Step 5: Validate data
            validated_job = self._validate_job_data(job_data)
            
            logger.info(f"Successfully scraped: {validated_job.job_title}")
            
            return validated_job.model_dump()
            
        finally:
            if own_browser and browser:
                await browser.close()
    
    def _validate_job_data(self, job_data: Dict) -> JobPosting:
        """
        Validate job data against schema
        
        Args:
            job_data: Raw job data dictionary
            
        Returns:
            Validated JobPosting model
        """
        try:
            validated = JobPosting(**job_data)
            logger.info("Job data validation successful")
            return validated
            
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            raise ValueError(f"Job data validation failed: {e}")
    
    async def scrape_multiple(
        self,
        urls: list[str],
        save_individual: bool = True,
        save_combined: bool = True
    ) -> list[Dict]:
        """
        Scrape multiple job postings
        
        Args:
            urls: List of job posting URLs
            save_individual: Save each job to individual JSON file
            save_combined: Save all jobs to combined CSV file
            
        Returns:
            List of job data dictionaries
        """
        results = []
        failed_urls = []
        
        # Use a single browser instance for all scrapes
        async with BrowserScraper() as browser:
            for i, url in enumerate(urls, 1):
                logger.info(f"Processing {i}/{len(urls)}: {url}")
                
                try:
                    job_data = await self.scrape_job(url, browser=browser)
                    
                    if job_data:
                        results.append(job_data)
                        
                        # Save individual JSON
                        if save_individual:
                            self.storage.save_to_json(job_data)
                        
                        logger.info(f"✓ Completed: {job_data['job_title']}")
                    else:
                        failed_urls.append(url)
                        logger.warning(f"✗ Failed: {url}")
                        
                except Exception as e:
                    failed_urls.append(url)
                    logger.error(f"✗ Error processing {url}: {str(e)}")
        
        # Save combined CSV
        if save_combined and results:
            self.storage.save_to_csv(results, "all_jobs.csv")
            logger.info(f"Saved {len(results)} jobs to CSV")
        
        # Summary
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping Summary:")
        logger.info(f"  Total URLs: {len(urls)}")
        logger.info(f"  Successful: {len(results)}")
        logger.info(f"  Failed: {len(failed_urls)}")
        logger.info(f"{'='*60}")
        
        if failed_urls:
            logger.warning(f"Failed URLs: {failed_urls}")
        
        return results


# Convenience function
async def scrape_jobs(urls: list[str], **kwargs) -> list[Dict]:
    """
    Convenience function to scrape job postings
    
    Args:
        urls: List of job posting URLs
        **kwargs: Additional arguments for ScrapingPipeline.scrape_multiple
        
    Returns:
        List of job data dictionaries
    """
    pipeline = ScrapingPipeline()
    return await pipeline.scrape_multiple(urls, **kwargs)

