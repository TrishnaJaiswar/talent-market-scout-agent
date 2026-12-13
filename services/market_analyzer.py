
import statistics
from collections import Counter, defaultdict


BATCH_SIZE = 200


def _collect_salary_groups(jobs):
    salary_groups = defaultdict(list)

    for job in jobs:
        minimum = job.get("salary_min")
        maximum = job.get("salary_max")

        if minimum is None or maximum is None:
            continue

        try:
            minimum = float(minimum)
            maximum = float(maximum)
        except (TypeError, ValueError):
            continue

        if minimum <= 0 or maximum <= 0 or minimum > maximum:
            continue

        currency = job.get("salary_currency") or "Unknown"
        period = job.get("salary_period") or "unspecified"

        salary_groups[(currency, period)].append(
            (minimum + maximum) / 2
        )

    return salary_groups


def _build_compensation_analysis(total, salary_groups):
    currency_groups = []
    disclosed = sum(len(values) for values in salary_groups.values())

    for (currency, period), salaries in salary_groups.items():
        quartiles = (
            statistics.quantiles(salaries, n=4, method="inclusive")
            if len(salaries) > 1
            else [salaries[0], salaries[0], salaries[0]]
        )

        currency_groups.append({
            "currency": currency,
            "period": period,
            "salary_count": len(salaries),
            "median_salary": round(statistics.median(salaries), 2),
            "middle_50_percent": {
                "lower": round(quartiles[0], 2),
                "upper": round(quartiles[2], 2)
            }
        })

    single_group = currency_groups[0] if len(currency_groups) == 1 else None
    salary_sample_size = single_group["salary_count"] if single_group else 0

    if salary_sample_size == 0:
        reliability = "Unavailable"
    elif salary_sample_size < 5:
        reliability = "Very low"
    elif salary_sample_size < 10:
        reliability = "Low"
    elif salary_sample_size < 30:
        reliability = "Moderate"
    else:
        reliability = "Better coverage"

    return {
        "salary_disclosed_count": disclosed,
        "salary_missing_count": total - disclosed,
        "salary_sample_size": salary_sample_size,
        "salary_reliability": reliability,
        "disclosure_percentage": (
            round(disclosed / total * 100, 2) if total else 0
        ),
        "median_salary": (
            single_group["median_salary"] if single_group else None
        ),
        "middle_50_percent": (
            single_group["middle_50_percent"] if single_group else None
        ),
        "currency": (
            single_group["currency"]
            if single_group
            else currency_groups[0]["currency"]
            if currency_groups else "Unknown"
        ),
        "period": (
            single_group["period"]
            if single_group
            else currency_groups[0]["period"]
            if currency_groups else "unspecified"
        ),
        "currency_groups": currency_groups
    }


def analyze_compensation(jobs: list[dict]) -> dict:
    salary_groups = _collect_salary_groups(jobs)
    return _build_compensation_analysis(len(jobs), salary_groups)


def analyze_skills(jobs: list[dict]) -> dict:
    skill_counts = Counter()
    observed_names = {}
    total = len(jobs)

    aliases = {
        "py": "python",
        "ms excel": "excel",
        "powerbi": "power bi",
        "power-bi": "power bi",
        "js": "javascript",
    }

    display_names = {
        "python": "Python",
        "sql": "SQL",
        "excel": "Excel",
        "power bi": "Power BI",
        "tableau": "Tableau",
        "etl": "ETL",
        "javascript": "JavaScript",
        "machine learning": "Machine Learning",
        "deep learning": "Deep Learning",
        "nlp": "NLP",
        "aws": "AWS",
        "api": "API",
    }

    for job in jobs:
        job_skills = set()

        for skill in job.get("skills", []):
            original_name = str(skill).strip()

            if not original_name:
                continue

            normalized = original_name.lower()
            normalized = aliases.get(normalized, normalized)

            observed_names.setdefault(normalized, original_name)
            job_skills.add(normalized)

        skill_counts.update(job_skills)

    ranked_skills = [
        {
            "skill": display_names.get(
                skill,
                observed_names.get(skill, skill)
            ),
            "posting_count": count,
            "percentage": round(count / total * 100, 2),
        }
        for skill, count in skill_counts.most_common()
    ] if total else []

    return {
        "total_postings": total,
        "top_skills": ranked_skills,
    }


def analyze_demand(jobs: list[dict]) -> dict:
    total = len(jobs)

    if total == 0:
        return {
            "total_postings": 0,
            "companies_hiring": 0,
            "job_title_distribution": {},
            "demand_level": "Insufficient data"
        }

    title_counts = Counter(
        job.get("title", "Unknown") for job in jobs
    )

    companies = {
        job.get("company")
        for job in jobs
        if job.get("company")
    }

    return {
        "total_postings": total,
        "companies_hiring": len(companies),
        "job_title_distribution": dict(title_counts),
        "demand_level": (
            "High" if total >= 50
            else "Moderate" if total >= 20
            else "Limited"
        )
    }


def analyze_market_in_batches(
    jobs: list[dict],
    batch_size: int = BATCH_SIZE
) -> dict:
    """
    Analyze postings in batches and merge the underlying statistics.
    Salary observations are combined before calculating final quartiles.
    """

    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero.")

    if not jobs:
        return {
            "demand_analysis": analyze_demand([]),
            "compensation_analysis": analyze_compensation([]),
            "skills_analysis": analyze_skills([]),
            "batch_count": 0,
            "batch_size": batch_size
        }

    demand_total = 0
    companies = set()
    title_counts = Counter()
    skill_counts = Counter()
    skill_names = {}
    salary_groups = defaultdict(list)
    batch_count = 0

    for start in range(0, len(jobs), batch_size):
        batch = jobs[start:start + batch_size]
        batch_count += 1

        demand = analyze_demand(batch)
        skills = analyze_skills(batch)

        demand_total += demand["total_postings"]
        title_counts.update(demand["job_title_distribution"])

        companies.update(
            job.get("company")
            for job in batch
            if job.get("company")
        )

        for item in skills["top_skills"]:
            skill = item["skill"]
            skill_counts[skill] += item["posting_count"]
            skill_names.setdefault(skill, skill)

        batch_salary_groups = _collect_salary_groups(batch)

        for key, values in batch_salary_groups.items():
            salary_groups[key].extend(values)

    total = len(jobs)

    demand_analysis = {
        "total_postings": demand_total,
        "companies_hiring": len(companies),
        "job_title_distribution": dict(title_counts),
        "demand_level": (
            "High" if demand_total >= 50
            else "Moderate" if demand_total >= 20
            else "Limited"
        )
    }

    skills_analysis = {
        "total_postings": total,
        "top_skills": [
            {
                "skill": skill,
                "posting_count": count,
                "percentage": round(count / total * 100, 2)
            }
            for skill, count in skill_counts.most_common()
        ]
    }

    compensation_analysis = _build_compensation_analysis(
        total,
        salary_groups
    )

    return {
        "demand_analysis": demand_analysis,
        "compensation_analysis": compensation_analysis,
        "skills_analysis": skills_analysis,
        "batch_count": batch_count,
        "batch_size": batch_size
    }
