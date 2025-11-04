"""
HTML cleaning and preprocessing functions.
"""

import logging
from bs4 import BeautifulSoup, Tag
from typing import Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class HTMLParser:
    """HTML cleaning and parsing utilities"""
    
    @staticmethod
    def detect_job_board(url: str) -> Optional[str]:
        """
        Detect which job board the URL belongs to
        
        Args:
            url: Job posting URL
            
        Returns:
            Job board name (lowercase) or None
        """
        domain = urlparse(url).netloc.lower()
        
        if 'linkedin.com' in domain:
            return 'linkedin'
        elif 'indeed.com' in domain:
            return 'indeed'
        elif 'glassdoor.com' in domain:
            return 'glassdoor'
        elif 'wellfound.com' in domain or 'angel.co' in domain:
            return 'wellfound'
        elif 'greenhouse.io' in domain:
            return 'greenhouse'
        elif 'lever.co' in domain:
            return 'lever'
        elif 'workday.com' in domain or 'myworkdayjobs.com' in domain:
            return 'workday'
        else:
            return 'unknown'
    
    @staticmethod
    def clean_html(raw_html: str, url: str = '') -> str:
        """
        Clean HTML content and extract relevant text
        
        Args:
            raw_html: Raw HTML content
            url: Optional URL to help with job board-specific parsing
            
        Returns:
            Cleaned text content
        """
        soup = BeautifulSoup(raw_html, 'lxml')
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 
                            'iframe', 'noscript', 'meta', 'link']):
            element.decompose()
        
        # Try to find main job content based on job board
        job_board = HTMLParser.detect_job_board(url)
        main_content = HTMLParser._extract_main_content(soup, job_board)
        
        if main_content:
            soup = main_content
        
        # Get text with proper spacing
        text = soup.get_text(separator=' ', strip=True)
        
        # Clean up extra whitespace
        text = ' '.join(text.split())
        
        logger.info(f"Cleaned HTML: {len(text)} characters")
        
        return text
    
    @staticmethod
    def _extract_main_content(soup: BeautifulSoup, job_board: str) -> Optional[Tag]:
        """
        Extract main job content based on job board-specific selectors
        
        Args:
            soup: BeautifulSoup object
            job_board: Job board identifier
            
        Returns:
            Tag containing main content or None
        """
        selectors = {
            'linkedin': [
                'div.job-details',
                'article[data-job-details]',
                'div.jobs-description',
                'div.description__text'
            ],
            'indeed': [
                '#jobDescriptionText',
                'div.jobsearch-jobDescriptionText',
                'div#job-description'
            ],
            'glassdoor': [
                'div.jobDescriptionContent',
                'div[class*="JobDetails"]',
                'div.desc'
            ],
            'wellfound': [
                'div[class*="job-description"]',
                'div.job-details'
            ],
            'greenhouse': [
                'div#content',
                'div.application'
            ],
            'lever': [
                'div.posting',
                'div.section-wrapper'
            ],
            'workday': [
                'div[data-automation-id="jobPostingDescription"]',
                'div.Job_Description'
            ]
        }
        
        # Try job board-specific selectors
        if job_board in selectors:
            for selector in selectors[job_board]:
                element = soup.select_one(selector)
                if element:
                    logger.info(f"Found main content using selector: {selector}")
                    return element
        
        # Fallback: look for common patterns
        fallback_selectors = [
            'main',
            'article',
            'div[class*="job"]',
            'div[class*="description"]',
            'div[role="main"]'
        ]
        
        for selector in fallback_selectors:
            element = soup.select_one(selector)
            if element:
                logger.info(f"Found main content using fallback selector: {selector}")
                return element
        
        return None
    
    @staticmethod
    def extract_structured_data(soup: BeautifulSoup, job_board: str) -> dict:
        """
        Try to extract structured data using CSS selectors before AI parsing
        
        Args:
            soup: BeautifulSoup object
            job_board: Job board identifier
            
        Returns:
            Dictionary with extracted fields
        """
        data = {}
        
        # LinkedIn-specific extraction
        if job_board == 'linkedin':
            title_elem = soup.select_one('h1.job-title, h1.jobs-unified-top-card__job-title')
            if title_elem:
                data['job_title'] = title_elem.get_text(strip=True)
            
            company_elem = soup.select_one('a.jobs-unified-top-card__company-name')
            if company_elem:
                data['company_name'] = company_elem.get_text(strip=True)
        
        # Indeed-specific extraction
        elif job_board == 'indeed':
            title_elem = soup.select_one('h1.jobsearch-JobInfoHeader-title')
            if title_elem:
                data['job_title'] = title_elem.get_text(strip=True)
            
            company_elem = soup.select_one('div[data-company-name="true"]')
            if company_elem:
                data['company_name'] = company_elem.get_text(strip=True)
        
        # Glassdoor-specific extraction
        elif job_board == 'glassdoor':
            title_elem = soup.select_one('div[data-test="job-title"]')
            if title_elem:
                data['job_title'] = title_elem.get_text(strip=True)
            
            company_elem = soup.select_one('div[data-test="employer-name"]')
            if company_elem:
                data['company_name'] = company_elem.get_text(strip=True)
        
        return data

