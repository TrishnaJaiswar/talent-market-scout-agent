from services.report_generator import generate_markdown_report


def test_report_contains_main_sections():
    state = {
        "role": "AI Engineer",
        "location": "Mumbai",
        "total_postings": 10,
        "date_range": "last_30_days",
        "market_brief": {
            "executive_summary": "AI hiring demand is moderate.",
            "key_insights": [],
            "hiring_recommendations": [],
            "hiring_outlook": {
                "status": "Favourable",
                "explanation": "Hiring activity is moderate."
            },
            "data_limitations": []
        },
        "demand_analysis": {
            "total_postings": 10,
            "companies_hiring": 7,
            "demand_level": "Limited"
        },
        "compensation_analysis": {},
        "skills_analysis": {}
    }

    report = generate_markdown_report(state)

    assert "# Hiring Market Report: AI Engineer" in report
    assert "**Location:** Mumbai" in report
    assert "## Executive Summary" in report
    assert "## 1. Demand Analysis" in report
    assert "## 7. Data Limitations" in report


def test_report_formats_salary_and_skills():
    state = {
        "role": "Data Analyst",
        "location": "Bangalore",
        "total_postings": 2,
        "market_brief": {},
        "demand_analysis": {},
        "compensation_analysis": {
            "salary_disclosed_count": 2,
            "salary_missing_count": 0,
            "disclosure_percentage": 100,
            "currency_groups": [
                {
                    "currency": "INR",
                    "period": "unspecified",
                    "salary_count": 2,
                    "median_salary": 800000,
                    "middle_50_percent": {
                        "lower": 750000,
                        "upper": 850000
                    }
                }
            ]
        },
        "skills_analysis": {
            "top_skills": [
                {
                    "skill": "Python",
                    "posting_count": 2,
                    "percentage": 100
                },
                {
                    "skill": "SQL",
                    "posting_count": 1,
                    "percentage": 50
                }
            ]
        }
    }

    report = generate_markdown_report(state)

    assert "INR 800,000 per unspecified" in report
    assert "Python" in report
    assert "SQL" in report
    assert "Middle 50% range" in report


def test_report_handles_missing_salary_data():
    state = {
        "role": "AI Engineer",
        "location": "Mumbai",
        "compensation_analysis": {},
    }

    report = generate_markdown_report(state)

    assert "No valid salary data available." in report
    assert "No summary available." in report
    assert "No limitations recorded." in report