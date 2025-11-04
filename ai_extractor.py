"""
AI-powered data extraction using OpenAI API.
"""

import json
import logging
from typing import Dict, Optional
from openai import OpenAI
import tiktoken
from config import config
from models import JobPosting, Location, Salary, EducationalQualifications, Metadata

logger = logging.getLogger(__name__)


class AIExtractor:
    """OpenAI-powered job data extraction"""
    
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        """
        Initialize AI extractor
        
        Args:
            api_key: OpenAI API key (uses config if not provided)
            model: Model name (uses config if not provided)
        """
        self.api_key = api_key or config.OPENAI_API_KEY
        self.model = model or config.OPENAI_MODEL
        self.client = OpenAI(api_key=self.api_key)
        
        if not self.api_key:
            raise ValueError("OpenAI API key not provided")
        
        logger.info(f"AI Extractor initialized with model: {self.model}")
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for AI extraction"""
        return """You are an expert job posting data extraction system. 
Extract ALL relevant information from the provided job posting content and return 
it in the specified JSON format. Be thorough and accurate.

CRITICAL RULES:
1. Extract the COMPLETE job description without truncation
2. Parse salary information and normalize if possible
3. Identify all skills mentioned (technical and soft skills)
4. Extract responsibilities and requirements as separate lists
5. Set fields to null if information is not available
6. Standardize location information
7. Parse date formats to YYYY-MM-DD (if dates like "Posted 2 days ago", calculate the actual date)
8. Return ONLY valid JSON matching the schema - no additional text or explanation
9. If a field is not found, use null for strings/objects or empty array [] for lists
10. Be precise with experience_level: use only "Entry", "Mid", "Senior", or null

Return ONLY the JSON object, nothing else."""
    
    def _get_user_prompt(self, content: str, url: str, job_board: str) -> str:
        """
        Get user prompt for AI extraction
        
        Args:
            content: Cleaned HTML content
            url: Source URL
            job_board: Detected job board name
            
        Returns:
            User prompt string
        """
        # Truncate content if too long (keep within token limits)
        max_chars = 12000
        if len(content) > max_chars:
            content = content[:max_chars] + "\n... [content truncated]"
        
        return f"""Extract job posting information from this content:

Source URL: {url}
Job Board: {job_board}

Content:
{content}

Return the data in this exact JSON structure:
{{
  "job_title": "string or null",
  "company_name": "string or null",
  "company_url": "string or null",
  "location": {{
    "city": "string or null",
    "state": "string or null",
    "country": "string or null",
    "remote_type": "string or null"
  }},
  "employment_type": "string or null",
  "salary": {{
    "min": number or null,
    "max": number or null,
    "currency": "string or null",
    "period": "string or null"
  }},
  "job_description": "string (REQUIRED - must be at least 50 characters)",
  "responsibilities": ["string"],
  "requirements": ["string"],
  "skills": ["string"],
  "benefits": ["string"],
  "educational_qualifications": {{
    "degree": "string or null",
    "field_of_study": "string or null"
  }},
  "experience_level": "string or null",
  "date_posted": "string or null",
  "application_deadline": "string or null",
  "application_link": "string (REQUIRED - use the source URL if no specific application link found)"
}}"""
    
    def extract_job_data(self, content: str, url: str, job_board: str = 'unknown') -> Dict:
        """
        Extract job data using OpenAI API
        
        Args:
            content: Cleaned HTML content
            url: Source URL
            job_board: Detected job board name
            
        Returns:
            Dictionary with extracted job data
        """
        logger.info(f"Extracting job data with AI (model: {self.model})")
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": self._get_user_prompt(content, url, job_board)}
                ],
                temperature=0,  # Deterministic output
                max_tokens=4096,
                response_format={"type": "json_object"}  # Ensure JSON output
            )
            
            # Extract response content
            response_text = response.choices[0].message.content
            
            # Parse JSON
            job_data = json.loads(response_text)
            
            # Add metadata
            job_data['metadata'] = {
                'source_url': url,
                'job_board': job_board
            }
            
            # Ensure application_link is set
            if not job_data.get('application_link'):
                job_data['application_link'] = url
            
            logger.info(f"Successfully extracted job data: {job_data.get('job_title', 'Unknown')}")
            
            return job_data
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            raise ValueError(f"AI returned invalid JSON: {e}")
        except Exception as e:
            logger.error(f"Error during AI extraction: {e}")
            raise
    
    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text for the current model
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Token count
        """
        try:
            encoding = tiktoken.encoding_for_model(self.model)
            return len(encoding.encode(text))
        except KeyError:
            # Fallback to cl100k_base encoding (used by GPT-4)
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))


def extract_with_ai(html_content: str, url: str, job_board: str = 'unknown') -> Dict:
    """
    Convenience function to extract job data with AI
    
    Args:
        html_content: HTML content to extract from
        url: Source URL
        job_board: Job board name
        
    Returns:
        Extracted job data dictionary
    """
    extractor = AIExtractor()
    return extractor.extract_job_data(html_content, url, job_board)

