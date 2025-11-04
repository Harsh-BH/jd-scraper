#!/usr/bin/env python3
"""
Job Description Scraper - Main CLI Script

A robust job description scraper that accepts job posting URLs from various 
job sites and extracts structured job information.

Usage:
    python main.py <url1> [url2] [url3] ...
    python main.py --file urls.txt
    python main.py --url "https://linkedin.com/jobs/view/..."
"""

import asyncio
import argparse
import sys
from pathlib import Path
from typing import List

from config import config
from pipeline import ScrapingPipeline
from utils import setup_logging
import logging

logger = logging.getLogger(__name__)


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Scrape job postings from various job boards',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape a single URL
  python main.py --url "https://www.linkedin.com/jobs/view/12345"
  
  # Scrape multiple URLs
  python main.py --url "url1" --url "url2" --url "url3"
  
  # Scrape from a file (one URL per line)
  python main.py --file urls.txt
  
  # Scrape with custom options
  python main.py --file urls.txt --no-cache --no-robots --output-dir my_jobs
  
  # Pass URLs as positional arguments
  python main.py "url1" "url2" "url3"
        """
    )
    
    # URL input options
    url_group = parser.add_mutually_exclusive_group()
    url_group.add_argument(
        '-u', '--url',
        action='append',
        dest='urls',
        help='Job posting URL to scrape (can be used multiple times)'
    )
    url_group.add_argument(
        '-f', '--file',
        type=str,
        help='File containing job URLs (one per line)'
    )
    url_group.add_argument(
        'urls_positional',
        nargs='*',
        help='Job posting URLs as positional arguments'
    )
    
    # Output options
    parser.add_argument(
        '-o', '--output-dir',
        type=str,
        default=None,
        help=f'Output directory for scraped data (default: {config.OUTPUT_DIR})'
    )
    parser.add_argument(
        '--no-individual',
        action='store_true',
        help='Do not save individual JSON files for each job'
    )
    parser.add_argument(
        '--no-combined',
        action='store_true',
        help='Do not save combined CSV file'
    )
    
    # Scraping options
    parser.add_argument(
        '--no-cache',
        action='store_true',
        help='Disable caching'
    )
    parser.add_argument(
        '--no-robots',
        action='store_true',
        help='Skip robots.txt checking'
    )
    parser.add_argument(
        '--no-rate-limit',
        action='store_true',
        help='Disable rate limiting'
    )
    parser.add_argument(
        '--force-refresh',
        action='store_true',
        help='Force refresh even if cached'
    )
    
    # Configuration options
    parser.add_argument(
        '--model',
        type=str,
        default=config.OPENAI_MODEL,
        help=f'OpenAI model to use (default: {config.OPENAI_MODEL})'
    )
    parser.add_argument(
        '--log-level',
        type=str,
        default=config.LOG_LEVEL,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help=f'Logging level (default: {config.LOG_LEVEL})'
    )
    
    return parser.parse_args()


def load_urls_from_file(filepath: str) -> List[str]:
    """
    Load URLs from a text file
    
    Args:
        filepath: Path to file containing URLs
        
    Returns:
        List of URLs
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        
        logger.info(f"Loaded {len(urls)} URLs from {filepath}")
        return urls
        
    except FileNotFoundError:
        logger.error(f"File not found: {filepath}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error reading file {filepath}: {e}")
        sys.exit(1)


def validate_urls(urls: List[str]) -> List[str]:
    """
    Validate URLs
    
    Args:
        urls: List of URLs to validate
        
    Returns:
        List of valid URLs
    """
    valid_urls = []
    
    for url in urls:
        if url.startswith('http://') or url.startswith('https://'):
            valid_urls.append(url)
        else:
            logger.warning(f"Invalid URL (skipping): {url}")
    
    return valid_urls


async def main_async(args):
    """
    Main async function
    
    Args:
        args: Parsed command line arguments
    """
    # Setup logging
    setup_logging(args.log_level)
    
    # Validate configuration
    try:
        config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        logger.error("Please set OPENAI_API_KEY in .env file or environment variables")
        sys.exit(1)
    
    # Get URLs
    urls = []
    if args.file:
        urls = load_urls_from_file(args.file)
    elif args.urls:
        urls = args.urls
    elif args.urls_positional:
        urls = args.urls_positional
    else:
        logger.error("No URLs provided. Use --url, --file, or provide URLs as arguments.")
        logger.error("Run with --help for usage information")
        sys.exit(1)
    
    # Validate URLs
    urls = validate_urls(urls)
    
    if not urls:
        logger.error("No valid URLs to scrape")
        sys.exit(1)
    
    logger.info(f"Starting scraper with {len(urls)} URL(s)")
    logger.info(f"Output directory: {config.OUTPUT_DIR}")
    logger.info(f"OpenAI model: {args.model}")
    
    # Update config if custom output directory provided
    if args.output_dir:
        config.OUTPUT_DIR = Path(args.output_dir)
        config.OUTPUT_DIR.mkdir(exist_ok=True)
    
    # Update model if provided
    if args.model != config.OPENAI_MODEL:
        config.OPENAI_MODEL = args.model
    
    # Create pipeline
    pipeline = ScrapingPipeline(
        use_cache=not args.no_cache,
        check_robots=not args.no_robots,
        rate_limit=not args.no_rate_limit
    )
    
    # Scrape jobs
    try:
        results = await pipeline.scrape_multiple(
            urls,
            save_individual=not args.no_individual,
            save_combined=not args.no_combined
        )
        
        if results:
            logger.info(f"\n{'='*60}")
            logger.info(f"SUCCESS! Scraped {len(results)} job posting(s)")
            logger.info(f"Output saved to: {config.OUTPUT_DIR}")
            logger.info(f"{'='*60}")
            sys.exit(0)
        else:
            logger.error("Failed to scrape any job postings")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.warning("\nScraping interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


def main():
    """Main entry point"""
    args = parse_arguments()
    
    try:
        asyncio.run(main_async(args))
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(130)


if __name__ == "__main__":
    main()

