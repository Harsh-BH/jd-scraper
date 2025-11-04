"""
Data models for job posting validation using Pydantic.
"""

from pydantic import BaseModel, Field, field_validator, HttpUrl
from typing import Optional, List
from datetime import datetime


class Location(BaseModel):
    """Location information for job posting"""
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    remote_type: Optional[str] = None  # Remote/Hybrid/On-site


class Salary(BaseModel):
    """Salary information"""
    min: Optional[float] = None
    max: Optional[float] = None
    currency: Optional[str] = "USD"
    period: Optional[str] = None  # Annual/Monthly/Hourly


class EducationalQualifications(BaseModel):
    """Educational requirements"""
    degree: Optional[str] = None
    field_of_study: Optional[str] = None


class Metadata(BaseModel):
    """Metadata about the scraping process"""
    scraped_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    source_url: str
    job_board: Optional[str] = None


class JobPosting(BaseModel):
    """Complete job posting data structure"""
    job_title: str
    company_name: str
    company_url: Optional[str] = None
    location: Location
    employment_type: Optional[str] = None  # Full-time/Part-time/Contract/Internship
    salary: Optional[Salary] = None
    job_description: str
    responsibilities: Optional[List[str]] = Field(default_factory=list)
    requirements: Optional[List[str]] = Field(default_factory=list)
    skills: Optional[List[str]] = Field(default_factory=list)
    benefits: Optional[List[str]] = Field(default_factory=list)
    educational_qualifications: Optional[EducationalQualifications] = None
    experience_level: Optional[str] = None  # Entry/Mid/Senior
    date_posted: Optional[str] = None  # YYYY-MM-DD format
    application_deadline: Optional[str] = None  # YYYY-MM-DD format
    application_link: str
    metadata: Metadata

    @field_validator('job_description')
    @classmethod
    def description_not_empty(cls, v: str) -> str:
        """Validate that job description is not empty"""
        if not v or len(v.strip()) < 50:
            raise ValueError('Job description too short or empty (minimum 50 characters)')
        return v.strip()

    @field_validator('job_title', 'company_name')
    @classmethod
    def string_not_empty(cls, v: str) -> str:
        """Validate that required string fields are not empty"""
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()

    @field_validator('application_link')
    @classmethod
    def valid_url(cls, v: str) -> str:
        """Validate that application link is a valid URL"""
        if not v or not v.strip():
            raise ValueError('Application link cannot be empty')
        v = v.strip()
        if not (v.startswith('http://') or v.startswith('https://')):
            raise ValueError('Application link must be a valid HTTP/HTTPS URL')
        return v

    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "job_title": "Senior Software Engineer",
                "company_name": "Tech Corp",
                "company_url": "https://techcorp.com",
                "location": {
                    "city": "San Francisco",
                    "state": "CA",
                    "country": "USA",
                    "remote_type": "Hybrid"
                },
                "employment_type": "Full-time",
                "salary": {
                    "min": 150000,
                    "max": 200000,
                    "currency": "USD",
                    "period": "Annual"
                },
                "job_description": "We are looking for a talented Senior Software Engineer...",
                "responsibilities": [
                    "Design and implement scalable systems",
                    "Mentor junior developers"
                ],
                "requirements": [
                    "5+ years of software development experience",
                    "Strong knowledge of Python or Java"
                ],
                "skills": ["Python", "AWS", "Docker", "Kubernetes"],
                "benefits": ["Health insurance", "401k matching"],
                "educational_qualifications": {
                    "degree": "Bachelor's",
                    "field_of_study": "Computer Science"
                },
                "experience_level": "Senior",
                "date_posted": "2025-01-15",
                "application_deadline": "2025-02-15",
                "application_link": "https://techcorp.com/apply/12345",
                "metadata": {
                    "scraped_at": "2025-01-20T10:30:00",
                    "source_url": "https://linkedin.com/jobs/view/12345",
                    "job_board": "LinkedIn"
                }
            }
        }

