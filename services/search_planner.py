
def generate_search_titles(role: str) -> list[str]:
    """
    Generate relevant job-title variations for a given role.
    """

    role = role.strip()
    normalized_role = role.lower()

    title_variants = {
        "data analyst": [
            "Data Analyst",
            "Business Data Analyst",
            "Reporting Analyst",
            "Business Intelligence Analyst",
        ],
        "software engineer": [
            "Software Engineer",
            "Software Developer",
            "Backend Developer",
            "Full Stack Developer",
        ],
        "ai engineer": [
            "AI Engineer",
            "Artificial Intelligence Engineer",
            "Machine Learning Engineer",
            "Applied AI Engineer",
        ],
        "machine learning engineer": [
            "Machine Learning Engineer",
            "ML Engineer",
            "AI Engineer",
            "Applied Machine Learning Engineer",
        ],
    }

    if normalized_role in title_variants:
        return title_variants[normalized_role]

    # Unknown roles: retain the original title.
    return [role]
