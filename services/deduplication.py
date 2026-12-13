
from typing import Any


def deduplicate_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Remove duplicate job postings.

    Primary check: normalized job ID.
    Fallback check: normalized title + company + location
    when an ID is unavailable.
    """
    unique_jobs = []
    seen_ids = set()
    seen_combinations = set()

    for job in jobs:
        job_id = job.get("id")

        title = str(job.get("title") or "").strip().lower()
        company = str(job.get("company") or "").strip().lower()
        location = str(job.get("location") or "").strip().lower()

        if job_id is not None and str(job_id).strip():
            normalized_id = str(job_id).strip()

            if normalized_id in seen_ids:
                continue

            seen_ids.add(normalized_id)

        else:
            combination = (title, company, location)

            if combination in seen_combinations:
                continue

            seen_combinations.add(combination)

        unique_jobs.append(job)

    return unique_jobs
