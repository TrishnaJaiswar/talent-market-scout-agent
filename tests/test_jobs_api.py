
import requests
import pytest

import tools.jobs_api as jobs_api

from tools.jobs_api import (
    extract_skills,
    normalize_job,
    search_adzuna_jobs
)


# --------------------------------------------------
# EXISTING SKILL EXTRACTION TESTS
# --------------------------------------------------

def test_extract_skills():
    text = (
        "Technical skills: Python, SQL, LangGraph, "
        "CrewAI, FastAPI, Kubernetes and Terraform."
    )

    result = extract_skills(text)

    assert "Python" in result
    assert "LangGraph" in result
    assert "CrewAI" in result
    assert "Terraform" in result


def test_extract_skills_removes_generic_terms():
    text = (
        "Technical skills include Python, SQL, communication, "
        "teamwork, and leadership."
    )

    result = extract_skills(text)

    assert "Python" in result
    assert "SQL" in result
    assert "communication" not in result
    assert "teamwork" not in result


def test_extract_skills_removes_duplicates():
    text = (
        "Technical skills: Python, SQL. "
        "Experience with Python and LangGraph."
    )

    result = extract_skills(text)

    assert len(result) == len(
        set(skill.lower() for skill in result)
    )


def test_normalize_job():
    raw_job = {
        "id": "12345",
        "title": "Junior AI Engineer",
        "company": {"display_name": "Test Company"},
        "location": {"display_name": "Mumbai"},
        "description": "Technical skills: Python, LangGraph and FastAPI.",
        "salary_min": 600000,
        "salary_max": 900000,
        "created": "2026-12-12T10:00:00Z",
        "redirect_url": "https://example.com/job/12345",
    }

    result = normalize_job(raw_job, "in")

    assert result["id"] == "12345"
    assert result["title"] == "Junior AI Engineer"
    assert result["company"] == "Test Company"
    assert result["location"] == "Mumbai"
    assert result["salary_currency"] == "INR"
    assert "Python" in result["skills"]


def test_extract_skills_ignores_marketing_phrases():
    text = (
        "Python, LangChain, RAG, PyTorch and AWS. "
        "Accelerate client impact, drive meaningful change, "
        "one, growth and excellent opportunities."
    )

    result = extract_skills(text)

    assert "Python" in result
    assert "LangChain" in result
    assert "RAG" in result
    assert "PyTorch" in result
    assert "AWS" in result
    assert "growth" not in result
    assert "client impact" not in result


# --------------------------------------------------
# API TEST HELPERS
# --------------------------------------------------

class MockResponse:

    def __init__(self, status_code=200, json_data=None,
                 json_error=None):
        self.status_code = status_code
        self.json_data = json_data or {"results": []}
        self.json_error = json_error

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP {self.status_code}"
            )

    def json(self):
        if self.json_error:
            raise self.json_error

        return self.json_data


def configure_api_credentials(monkeypatch):
    monkeypatch.setenv("ADZUNA_APP_ID", "test_app_id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "test_app_key")


def invoke_search():
    return search_adzuna_jobs.invoke({
        "roles": ["AI Engineer"],
        "location": "Bangalore, India"
    })


# --------------------------------------------------
# MISSING CREDENTIALS
# --------------------------------------------------

def test_search_missing_credentials(monkeypatch):
    monkeypatch.delenv("ADZUNA_APP_ID", raising=False)
    monkeypatch.delenv("ADZUNA_APP_KEY", raising=False)

    result = invoke_search()

    assert result["jobs"] == []
    assert "error" in result
    assert "credentials are missing" in result["error"]


# --------------------------------------------------
# EMPTY ROLE INPUT
# --------------------------------------------------

def test_search_empty_roles(monkeypatch):
    configure_api_credentials(monkeypatch)

    result = search_adzuna_jobs.invoke({
        "roles": [],
        "location": "Bangalore, India"
    })

    assert result["jobs"] == []
    assert "error" in result
    assert "role is required" in result["error"]


# --------------------------------------------------
# RATE LIMIT AND SERVER ERRORS
# --------------------------------------------------

@pytest.mark.parametrize(
    "status_code",
    [429, 500, 502, 503, 504]
)
def test_search_handles_server_errors(
    monkeypatch,
    status_code
):
    configure_api_credentials(monkeypatch)

    monkeypatch.setattr(
        jobs_api.requests,
        "get",
        lambda *args, **kwargs: MockResponse(
            status_code=status_code
        )
    )

    result = invoke_search()

    assert result["jobs"] == []
    assert "error" in result
    assert f"HTTP {status_code}" in result["error"]


# --------------------------------------------------
# AUTHENTICATION ERRORS
# --------------------------------------------------

@pytest.mark.parametrize(
    "status_code",
    [401, 403]
)
def test_search_handles_authentication_errors(
    monkeypatch,
    status_code
):
    configure_api_credentials(monkeypatch)

    monkeypatch.setattr(
        jobs_api.requests,
        "get",
        lambda *args, **kwargs: MockResponse(
            status_code=status_code
        )
    )

    result = invoke_search()

    assert result["jobs"] == []
    assert "authentication/access error" in result["error"]
    assert f"HTTP {status_code}" in result["error"]


# --------------------------------------------------
# REQUEST TIMEOUT
# --------------------------------------------------

def test_search_handles_timeout(monkeypatch):
    configure_api_credentials(monkeypatch)

    def raise_timeout(*args, **kwargs):
        raise requests.Timeout("Simulated timeout")

    monkeypatch.setattr(
        jobs_api.requests,
        "get",
        raise_timeout
    )

    result = invoke_search()

    assert result["jobs"] == []
    assert result["error"] == "Adzuna request timed out."


# --------------------------------------------------
# GENERAL REQUEST FAILURE
# --------------------------------------------------

def test_search_handles_request_exception(monkeypatch):
    configure_api_credentials(monkeypatch)

    def raise_connection_error(*args, **kwargs):
        raise requests.ConnectionError("Simulated connection error")

    monkeypatch.setattr(
        jobs_api.requests,
        "get",
        raise_connection_error
    )

    result = invoke_search()

    assert result["jobs"] == []
    assert "Adzuna request failed" in result["error"]
    assert "ConnectionError" in result["error"]


# --------------------------------------------------
# INVALID JSON RESPONSE
# --------------------------------------------------

def test_search_handles_invalid_json(monkeypatch):
    configure_api_credentials(monkeypatch)

    monkeypatch.setattr(
        jobs_api.requests,
        "get",
        lambda *args, **kwargs: MockResponse(
            status_code=200,
            json_error=ValueError("Invalid JSON")
        )
    )

    result = invoke_search()

    assert result["jobs"] == []
    assert result["error"] == (
        "Adzuna returned an invalid JSON response."
    )
