"""
Data storage functions for saving job postings.
"""

import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from config import config
from models import JobPosting

logger = logging.getLogger(__name__)


class DataStorage:
    """Handle data storage in various formats"""
    
    def __init__(self, output_dir: Path = None):
        """
        Initialize data storage
        
        Args:
            output_dir: Directory for output files (uses config if not provided)
        """
        self.output_dir = output_dir or config.OUTPUT_DIR
        self.output_dir.mkdir(exist_ok=True)
    
    def save_to_json(self, job_data: Dict, filename: str = None) -> Path:
        """
        Save job data to JSON file
        
        Args:
            job_data: Job posting data dictionary
            filename: Optional custom filename
            
        Returns:
            Path to saved file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            job_title = job_data.get('job_title', 'unknown').replace(' ', '_')
            # Clean job title for filename
            job_title = ''.join(c for c in job_title if c.isalnum() or c == '_')[:50]
            filename = f"job_{job_title}_{timestamp}.json"
        
        filepath = self.output_dir / filename
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(job_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved job data to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error saving JSON file {filepath}: {e}")
            raise
    
    def save_to_csv(self, job_data_list: List[Dict], filename: str = "jobs.csv") -> Path:
        """
        Save multiple job postings to CSV file
        
        Args:
            job_data_list: List of job posting data dictionaries
            filename: CSV filename
            
        Returns:
            Path to saved file
        """
        if not job_data_list:
            logger.warning("No job data to save to CSV")
            return None
        
        filepath = self.output_dir / filename
        
        try:
            # Flatten nested dictionaries for CSV
            flattened_data = []
            for job in job_data_list:
                flattened = self._flatten_dict(job)
                flattened_data.append(flattened)
            
            # Get all possible keys
            all_keys = set()
            for item in flattened_data:
                all_keys.update(item.keys())
            
            # Sort keys for consistent column order
            sorted_keys = sorted(all_keys)
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=sorted_keys)
                writer.writeheader()
                writer.writerows(flattened_data)
            
            logger.info(f"Saved {len(job_data_list)} jobs to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error saving CSV file {filepath}: {e}")
            raise
    
    def _flatten_dict(self, d: Dict, parent_key: str = '', sep: str = '_') -> Dict:
        """
        Flatten nested dictionary
        
        Args:
            d: Dictionary to flatten
            parent_key: Parent key for nested items
            sep: Separator for nested keys
            
        Returns:
            Flattened dictionary
        """
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Convert lists to comma-separated strings
                items.append((new_key, ', '.join(str(item) for item in v)))
            else:
                items.append((new_key, v))
        
        return dict(items)
    
    def append_to_csv(self, job_data: Dict, filename: str = "jobs.csv"):
        """
        Append a single job posting to existing CSV file
        
        Args:
            job_data: Job posting data dictionary
            filename: CSV filename
        """
        filepath = self.output_dir / filename
        
        flattened = self._flatten_dict(job_data)
        
        # Check if file exists
        file_exists = filepath.exists()
        
        try:
            # If file exists, read headers to ensure consistency
            if file_exists:
                with open(filepath, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    existing_fieldnames = reader.fieldnames
                
                # Merge fieldnames
                all_fieldnames = list(existing_fieldnames) + [
                    k for k in flattened.keys() if k not in existing_fieldnames
                ]
            else:
                all_fieldnames = sorted(flattened.keys())
            
            # Write/append data
            mode = 'a' if file_exists else 'w'
            with open(filepath, mode, newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=all_fieldnames)
                
                if not file_exists:
                    writer.writeheader()
                
                writer.writerow(flattened)
            
            logger.info(f"Appended job data to {filepath}")
            
        except Exception as e:
            logger.error(f"Error appending to CSV file {filepath}: {e}")
            raise
    
    def load_from_json(self, filepath: Path) -> Dict:
        """
        Load job data from JSON file
        
        Args:
            filepath: Path to JSON file
            
        Returns:
            Job data dictionary
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Loaded job data from {filepath}")
            return data
            
        except Exception as e:
            logger.error(f"Error loading JSON file {filepath}: {e}")
            raise
    
    def get_all_jobs(self) -> List[Dict]:
        """
        Load all job postings from output directory
        
        Returns:
            List of job data dictionaries
        """
        jobs = []
        
        for json_file in self.output_dir.glob("job_*.json"):
            try:
                job_data = self.load_from_json(json_file)
                jobs.append(job_data)
            except Exception as e:
                logger.warning(f"Could not load {json_file}: {e}")
        
        logger.info(f"Loaded {len(jobs)} jobs from {self.output_dir}")
        return jobs


# Convenience functions
storage = DataStorage()


def save_job_json(job_data: Dict, filename: str = None) -> Path:
    """
    Save job posting to JSON
    
    Args:
        job_data: Job data dictionary
        filename: Optional filename
        
    Returns:
        Path to saved file
    """
    return storage.save_to_json(job_data, filename)


def save_jobs_csv(job_data_list: List[Dict], filename: str = "jobs.csv") -> Path:
    """
    Save multiple jobs to CSV
    
    Args:
        job_data_list: List of job data dictionaries
        filename: CSV filename
        
    Returns:
        Path to saved file
    """
    return storage.save_to_csv(job_data_list, filename)


def append_job_csv(job_data: Dict, filename: str = "jobs.csv"):
    """
    Append job to CSV
    
    Args:
        job_data: Job data dictionary
        filename: CSV filename
    """
    storage.append_to_csv(job_data, filename)

