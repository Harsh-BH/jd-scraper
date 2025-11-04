#!/usr/bin/env python3
"""
Simple example script demonstrating how to use the Job Description Scraper.

This script shows various ways to use the scraper programmatically.
"""

import asyncio
import sys
from pathlib import Path

# Add current directory to path if running as standalone script
sys.path.insert(0, str(Path(__file__).parent))

from pipeline import ScrapingPipeline, scrape_jobs
from storage import DataStorage
from utils import setup_logging
from config import config


async def example_1_simple_scrape():
    """Example 1: Scrape a single job posting"""
    print("\n" + "="*60)
    print("Example 1: Simple Single Job Scrape")
    print("="*60)
    
    url = "https://example.com/job-posting"  # Replace with real URL
    
    pipeline = ScrapingPipeline()
    job_data = await pipeline.scrape_job(url)
    
    if job_data:
        print(f"\n✓ Successfully scraped:")
        print(f"  Title: {job_data['job_title']}")
        print(f"  Company: {job_data['company_name']}")
        print(f"  Location: {job_data['location']['city']}, {job_data['location']['state']}")
        print(f"  Skills: {', '.join(job_data['skills'][:5])}")
    else:
        print("✗ Failed to scrape job")


async def example_2_multiple_jobs():
    """Example 2: Scrape multiple jobs"""
    print("\n" + "="*60)
    print("Example 2: Scrape Multiple Jobs")
    print("="*60)
    
    urls = [
        "https://linkedin.com/jobs/view/123",  # Replace with real URLs
        "https://indeed.com/viewjob?jk=456",
        "https://glassdoor.com/job-listing/789",
    ]
    
    # Use convenience function
    results = await scrape_jobs(urls)
    
    print(f"\n✓ Scraped {len(results)} jobs:")
    for i, job in enumerate(results, 1):
        print(f"  {i}. {job['job_title']} at {job['company_name']}")


async def example_3_custom_pipeline():
    """Example 3: Custom pipeline with options"""
    print("\n" + "="*60)
    print("Example 3: Custom Pipeline Configuration")
    print("="*60)
    
    # Create pipeline with custom settings
    pipeline = ScrapingPipeline(
        use_cache=True,      # Enable caching
        check_robots=True,   # Check robots.txt
        rate_limit=True      # Apply rate limiting
    )
    
    urls = ["https://example.com/job1", "https://example.com/job2"]
    
    # Scrape with custom options
    results = await pipeline.scrape_multiple(
        urls,
        save_individual=True,   # Save individual JSON files
        save_combined=True      # Save combined CSV
    )
    
    print(f"\n✓ Processed {len(results)} jobs")
    print(f"  Output directory: {config.OUTPUT_DIR}")


async def example_4_with_filtering():
    """Example 4: Scrape and filter results"""
    print("\n" + "="*60)
    print("Example 4: Scrape with Filtering")
    print("="*60)
    
    urls = ["url1", "url2", "url3"]  # Replace with real URLs
    
    pipeline = ScrapingPipeline()
    results = await pipeline.scrape_multiple(
        urls,
        save_individual=False,
        save_combined=False
    )
    
    # Filter for remote jobs
    remote_jobs = [
        job for job in results 
        if job.get('location', {}).get('remote_type') == 'Remote'
    ]
    
    print(f"\n✓ Found {len(remote_jobs)} remote jobs out of {len(results)} total")
    
    # Filter for senior positions
    senior_jobs = [
        job for job in results 
        if job.get('experience_level') == 'Senior'
    ]
    
    print(f"✓ Found {len(senior_jobs)} senior positions")
    
    # Save filtered results
    if remote_jobs:
        storage = DataStorage()
        storage.save_to_csv(remote_jobs, "remote_jobs.csv")
        print(f"\n✓ Saved remote jobs to output/remote_jobs.csv")


async def example_5_error_handling():
    """Example 5: Error handling and validation"""
    print("\n" + "="*60)
    print("Example 5: Error Handling")
    print("="*60)
    
    urls = [
        "https://example.com/valid-job",
        "https://example.com/invalid-url",
        "https://example.com/another-job",
    ]
    
    pipeline = ScrapingPipeline()
    successful = []
    failed = []
    
    for url in urls:
        try:
            job_data = await pipeline.scrape_job(url)
            if job_data:
                successful.append(job_data)
                print(f"✓ {url}: {job_data['job_title']}")
            else:
                failed.append(url)
                print(f"✗ {url}: Failed")
        except Exception as e:
            failed.append(url)
            print(f"✗ {url}: Error - {str(e)}")
    
    print(f"\nSummary:")
    print(f"  Successful: {len(successful)}")
    print(f"  Failed: {len(failed)}")


async def example_6_load_and_analyze():
    """Example 6: Load and analyze scraped data"""
    print("\n" + "="*60)
    print("Example 6: Load and Analyze Data")
    print("="*60)
    
    storage = DataStorage()
    
    # Load all previously scraped jobs
    jobs = storage.get_all_jobs()
    
    if not jobs:
        print("No scraped jobs found. Run a scrape first!")
        return
    
    print(f"\n✓ Loaded {len(jobs)} jobs")
    
    # Analyze data
    companies = {}
    skills = {}
    locations = {}
    
    for job in jobs:
        # Count companies
        company = job.get('company_name', 'Unknown')
        companies[company] = companies.get(company, 0) + 1
        
        # Count skills
        for skill in job.get('skills', []):
            skills[skill] = skills.get(skill, 0) + 1
        
        # Count locations
        city = job.get('location', {}).get('city', 'Unknown')
        locations[city] = locations.get(city, 0) + 1
    
    # Print top results
    print("\nTop 5 Companies:")
    for company, count in sorted(companies.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  {company}: {count} jobs")
    
    print("\nTop 10 Skills:")
    for skill, count in sorted(skills.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {skill}: {count} mentions")
    
    print("\nTop 5 Locations:")
    for location, count in sorted(locations.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"  {location}: {count} jobs")


async def main():
    """Run all examples"""
    # Setup logging
    setup_logging('INFO')
    
    print("\n" + "="*60)
    print("Job Description Scraper - Usage Examples")
    print("="*60)
    print("\nNOTE: Replace example URLs with real job posting URLs")
    print("="*60)
    
    try:
        # Validate config first
        config.validate()
        
        # Run examples (comment out the ones you don't want to run)
        
        # await example_1_simple_scrape()
        # await example_2_multiple_jobs()
        # await example_3_custom_pipeline()
        # await example_4_with_filtering()
        # await example_5_error_handling()
        await example_6_load_and_analyze()  # This one works without scraping
        
        print("\n" + "="*60)
        print("Examples completed!")
        print("="*60)
        
    except ValueError as e:
        print(f"\n✗ Configuration error: {e}")
        print("\nPlease:")
        print("1. Create a .env file")
        print("2. Add your OpenAI API key: OPENAI_API_KEY=sk-your-key")
        print("3. Run again")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    print("\n" + "="*60)
    print("To use this script:")
    print("1. Edit the URLs in each example function")
    print("2. Uncomment the example you want to run in main()")
    print("3. Run: python example.py")
    print("="*60)
    
    asyncio.run(main())

