"""
Simple test script to verify scraper setup and functionality.

Run this to test your scraper configuration before scraping real jobs.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from config import config
from models import JobPosting, Location, Salary, Metadata
from html_parser import HTMLParser
import logging

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_config():
    """Test configuration"""
    logger.info("Testing configuration...")
    
    try:
        config.validate()
        logger.info("✓ Configuration valid")
        logger.info(f"  - OpenAI API Key: {'*' * 20}{config.OPENAI_API_KEY[-4:]}")
        logger.info(f"  - Model: {config.OPENAI_MODEL}")
        logger.info(f"  - Output Dir: {config.OUTPUT_DIR}")
        return True
    except Exception as e:
        logger.error(f"✗ Configuration error: {e}")
        return False


def test_models():
    """Test Pydantic models"""
    logger.info("\nTesting data models...")
    
    try:
        # Create test job posting
        job = JobPosting(
            job_title="Senior Software Engineer",
            company_name="Test Company",
            location=Location(
                city="San Francisco",
                state="CA",
                country="USA",
                remote_type="Hybrid"
            ),
            employment_type="Full-time",
            salary=Salary(
                min=150000,
                max=200000,
                currency="USD",
                period="Annual"
            ),
            job_description="This is a test job description that is more than 50 characters long to pass validation.",
            skills=["Python", "AWS", "Docker"],
            application_link="https://example.com/apply",
            metadata=Metadata(
                source_url="https://example.com/job/123",
                job_board="test"
            )
        )
        
        logger.info("✓ Data models working correctly")
        logger.info(f"  - Created job: {job.job_title}")
        return True
        
    except Exception as e:
        logger.error(f"✗ Model validation error: {e}")
        return False


def test_html_parser():
    """Test HTML parser"""
    logger.info("\nTesting HTML parser...")
    
    try:
        parser = HTMLParser()
        
        # Test job board detection
        test_urls = {
            "https://www.linkedin.com/jobs/view/123": "linkedin",
            "https://www.indeed.com/viewjob?jk=456": "indeed",
            "https://www.glassdoor.com/job-listing": "glassdoor",
        }
        
        for url, expected_board in test_urls.items():
            detected = parser.detect_job_board(url)
            if detected == expected_board:
                logger.info(f"  ✓ {url[:40]}... → {detected}")
            else:
                logger.warning(f"  ✗ {url[:40]}... → {detected} (expected {expected_board})")
        
        # Test HTML cleaning
        test_html = """
        <html>
            <head><script>alert('test')</script></head>
            <body>
                <h1>Job Title</h1>
                <p>Job description here</p>
                <footer>Footer content</footer>
            </body>
        </html>
        """
        
        cleaned = parser.clean_html(test_html)
        if "Job Title" in cleaned and "Job description" in cleaned and "alert" not in cleaned:
            logger.info("✓ HTML cleaning working correctly")
            return True
        else:
            logger.warning("✗ HTML cleaning may have issues")
            return False
            
    except Exception as e:
        logger.error(f"✗ HTML parser error: {e}")
        return False


async def test_browser():
    """Test browser automation"""
    logger.info("\nTesting browser automation...")
    
    try:
        from scraper import BrowserScraper
        
        async with BrowserScraper() as scraper:
            logger.info("✓ Browser initialized successfully")
            
            # Test with a simple page
            test_url = "https://example.com"
            logger.info(f"  Testing page load: {test_url}")
            html = await scraper.scrape_url(test_url)
            
            if html and len(html) > 0:
                logger.info(f"✓ Browser scraping working (loaded {len(html)} bytes)")
                return True
            else:
                logger.warning("✗ Browser scraping returned empty content")
                return False
                
    except Exception as e:
        logger.error(f"✗ Browser error: {e}")
        logger.error("  Make sure Playwright is installed: playwright install chromium")
        return False


def test_openai():
    """Test OpenAI connection"""
    logger.info("\nTesting OpenAI API...")
    
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=config.OPENAI_API_KEY)
        
        # Simple test request
        response = client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {"role": "user", "content": "Say 'test successful' if you can read this."}
            ],
            max_tokens=10
        )
        
        result = response.choices[0].message.content
        logger.info(f"✓ OpenAI API working")
        logger.info(f"  - Model: {config.OPENAI_MODEL}")
        logger.info(f"  - Response: {result}")
        return True
        
    except Exception as e:
        logger.error(f"✗ OpenAI API error: {e}")
        logger.error("  Check your API key and internet connection")
        return False


async def main():
    """Run all tests"""
    logger.info("="*60)
    logger.info("Job Description Scraper - System Test")
    logger.info("="*60)
    
    results = {
        "Configuration": test_config(),
        "Data Models": test_models(),
        "HTML Parser": test_html_parser(),
        "Browser Automation": await test_browser(),
        "OpenAI API": test_openai()
    }
    
    logger.info("\n" + "="*60)
    logger.info("Test Summary")
    logger.info("="*60)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        logger.info(f"{test_name:.<40} {status}")
    
    all_passed = all(results.values())
    
    logger.info("="*60)
    if all_passed:
        logger.info("✓ All tests passed! Your scraper is ready to use.")
        logger.info("\nTry running: python main.py --url '<job_url>'")
    else:
        logger.error("✗ Some tests failed. Please fix the issues above.")
        logger.info("\nCommon fixes:")
        logger.info("  - Set OPENAI_API_KEY in .env file")
        logger.info("  - Run: playwright install chromium")
        logger.info("  - Check internet connection")
    
    logger.info("="*60)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

