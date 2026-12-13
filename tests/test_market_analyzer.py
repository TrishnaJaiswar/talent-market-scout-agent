
from services.market_analyzer import (
    analyze_demand,
    analyze_compensation,
    analyze_skills,
    analyze_market_in_batches,
)


def make_jobs(count):
    return [
        {
            "id": str(i),
            "title": "AI Engineer",
            "company": f"Company {i % 10}",
            "salary_min": 80000 + i,
            "salary_max": 120000 + i,
            "salary_currency": "INR",
            "salary_period": "unspecified",
            "skills": ["Python", "SQL", "LangChain"]
        }
        for i in range(count)
    ]


def test_analyze_demand():
    jobs = [
        {"title": "AI Engineer", "company": "A"},
        {"title": "AI Engineer", "company": "B"},
        {"title": "ML Engineer", "company": "A"},
    ]

    result = analyze_demand(jobs)

    assert result["total_postings"] == 3
    assert result["companies_hiring"] == 2
    assert result["demand_level"] == "Limited"


def test_analyze_compensation():
    jobs = [
        {
            "salary_min": 600000,
            "salary_max": 900000,
            "salary_currency": "INR",
            "salary_period": "unspecified",
        },
        {
            "salary_min": 800000,
            "salary_max": 1000000,
            "salary_currency": "INR",
            "salary_period": "unspecified",
        },
        {
            "salary_min": None,
            "salary_max": None,
        },
    ]

    result = analyze_compensation(jobs)

    assert result["salary_disclosed_count"] == 2
    assert result["salary_missing_count"] == 1
    assert result["median_salary"] == 825000
    assert result["currency"] == "INR"


def test_analyze_skills():
    jobs = [
        {"skills": ["Python", "SQL", "Python", "LangGraph"]},
        {"skills": ["Python", "FastAPI", "SQL"]},
        {"skills": ["LangGraph", "Docker"]},
    ]

    result = analyze_skills(jobs)

    skills = {
        item["skill"]: item["posting_count"]
        for item in result["top_skills"]
    }

    assert skills["Python"] == 2
    assert skills["SQL"] == 2
    assert skills["LangGraph"] == 2
    assert skills["Docker"] == 1


def test_batch_processing_boundaries():
    expected = {
        0: 0,
        50: 1,
        200: 1,
        201: 2,
        400: 2,
        450: 3,
    }

    for count, expected_batches in expected.items():
        result = analyze_market_in_batches(make_jobs(count))

        assert result["batch_count"] == expected_batches
        assert result["demand_analysis"]["total_postings"] == count
        assert result["skills_analysis"]["total_postings"] == count


def test_batch_processing_merges_companies_and_titles():
    jobs = make_jobs(450)

    jobs[0]["title"] = "ML Engineer"
    jobs[201]["title"] = "Data Engineer"

    result = analyze_market_in_batches(jobs)

    demand = result["demand_analysis"]

    assert demand["total_postings"] == 450
    assert demand["companies_hiring"] == 10
    assert demand["job_title_distribution"]["ML Engineer"] == 1
    assert demand["job_title_distribution"]["Data Engineer"] == 1


def test_batch_processing_merges_skills_once_per_posting():
    jobs = make_jobs(450)

    jobs[0]["skills"] = ["Python", "Python", "SQL"]
    jobs[1]["skills"] = ["Python", "SQL"]

    result = analyze_market_in_batches(jobs)

    skills = {
        item["skill"]: item["posting_count"]
        for item in result["skills_analysis"]["top_skills"]
    }

    assert skills["Python"] == 450
    assert skills["SQL"] == 450
    assert skills["LangChain"] == 448


def test_batch_processing_merges_salary_statistics():
    jobs = make_jobs(450)

    result = analyze_market_in_batches(jobs)

    compensation = result["compensation_analysis"]

    assert compensation["salary_disclosed_count"] == 450
    assert compensation["salary_missing_count"] == 0
    assert compensation["salary_sample_size"] == 450
    assert compensation["currency"] == "INR"
    assert compensation["period"] == "unspecified"
    assert compensation["median_salary"] == 100224.5
    assert compensation["salary_reliability"] == "Better coverage"


def test_batch_processing_preserves_mixed_salary_groups():
    jobs = make_jobs(201)

    jobs[200]["salary_currency"] = "USD"
    jobs[200]["salary_period"] = "monthly"

    result = analyze_market_in_batches(jobs)

    compensation = result["compensation_analysis"]

    assert len(compensation["currency_groups"]) == 2
    assert compensation["median_salary"] is None
    assert compensation["salary_sample_size"] == 0
    assert compensation["salary_disclosed_count"] == 201


def test_invalid_batch_size():
    jobs = make_jobs(10)

    try:
        analyze_market_in_batches(jobs, batch_size=0)
        assert False, "Expected ValueError"
    except ValueError as error:
        assert "batch_size" in str(error)
