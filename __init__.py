"""
Job Description Scraper

A robust job description scraper that accepts job posting URLs from various 
job sites and extracts structured job information.
"""

__version__ = "1.0.0"
__author__ = "Job Description Scraper Team"
__license__ = "MIT"

from .pipeline import ScrapingPipeline, scrape_jobs
from .models import JobPosting, Location, Salary, EducationalQualifications, Metadata
from .scraper import BrowserScraper, scrape_job_url
from .ai_extractor import AIExtractor, extract_with_ai
from .storage import DataStorage, save_job_json, save_jobs_csv
from .html_parser import HTMLParser
from .config import config

__all__ = [
    "ScrapingPipeline",
    "scrape_jobs",
    "JobPosting",
    "Location",
    "Salary",
    "EducationalQualifications",
    "Metadata",
    "BrowserScraper",
    "scrape_job_url",
    "AIExtractor",
    "extract_with_ai",
    "DataStorage",
    "save_job_json",
    "save_jobs_csv",
    "HTMLParser",
    "config",
]

