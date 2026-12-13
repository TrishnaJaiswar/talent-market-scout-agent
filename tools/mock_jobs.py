
import json
from langchain_core.tools import tool


# Synthetic records for development and testing only.
# These are NOT real job advertisements.

SAMPLE_JOBS = [
    {
        "id": "TEST-001",
        "title": "Data Analyst",
        "company": "Example Analytics",
        "location": "Bangalore",
        "salary_min": 600000,
        "salary_max": 900000,
        "skills": ["Python", "SQL", "Power BI"],
        "source": "synthetic_test_data",
        "data_type": "synthetic"
    },
    {
        "id": "TEST-002",
        "title": "Business Data Analyst",
        "company": "Demo Insights",
        "location": "Bangalore",
        "salary_min": 700000,
        "salary_max": 1000000,
        "skills": ["SQL", "Excel", "Python"],
        "source": "synthetic_test_data",
        "data_type": "synthetic"
    },
    {
        "id": "TEST-003",
        "title": "Reporting Analyst",
        "company": "Sample Systems",
        "location": "Bangalore",
        "salary_min": None,
        "salary_max": None,
        "skills": ["Excel", "Power BI"],
        "source": "synthetic_test_data",
        "data_type": "synthetic"
    },
    {
        "id": "TEST-004",
        "title": "Software Engineer",
        "company": "Demo Software",
        "location": "Austin, Texas",
        "salary_min": 80000,
        "salary_max": 120000,
        "skills": ["Python", "FastAPI", "AWS"],
        "source": "synthetic_test_data",
        "data_type": "synthetic"
    }
]


@tool
def search_mock_jobs(roles: list[str], location: str) -> str:
    """
    Search synthetic job postings for multiple job-title variations
    in a specified location. Never present these records as real data.
    """
    matching_jobs = []
    seen_ids = set()

    for role in roles:
        role_terms = role.lower().split()

        for job in SAMPLE_JOBS:
            title_lower = job["title"].lower()
            job_location = job["location"].lower()

            role_matches = any(
                term in title_lower for term in role_terms
            )
            location_matches = (
                location.lower() in job_location
                or job_location in location.lower()
            )

            if role_matches and location_matches:
                if job["id"] not in seen_ids:
                    matching_jobs.append(job)
                    seen_ids.add(job["id"])

    return json.dumps({
        "source": "local_test_fixtures",
        "data_type": "synthetic",
        "total_returned": len(matching_jobs),
        "searched_roles": roles,
        "jobs": matching_jobs
    }, ensure_ascii=False)
