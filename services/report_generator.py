
def format_count(count, singular="posting", plural=None):
    """Return a count with the correct singular or plural label."""
    plural = plural or f"{singular}s"
    return f"{count} {singular if count == 1 else plural}"


def deduplicate_limitations(limitations):
    """Remove duplicate and overlapping report limitations."""
    cleaned = []
    seen = set()

    for limitation in limitations:
        text = str(limitation).strip()
        normalized = text.lower()

        if not text:
            continue

        if (
            "did not disclose valid salary data" in normalized
            or "salary disclosures are missing" in normalized
        ):
            key = "missing_salary_data"
        elif (
            "salary period" in normalized
            or "compensation period" in normalized
        ):
            key = "salary_period_unspecified"
        else:
            key = normalized

        if key in seen:
            continue

        seen.add(key)

        if key == "salary_period_unspecified":
            cleaned.append(
                "Some salary periods are unspecified; annual or monthly "
                "compensation cannot be assumed."
            )
        else:
            cleaned.append(text)

    return cleaned


def generate_markdown_report(state: dict) -> str:
    brief = state.get("market_brief") or {}
    demand = state.get("demand_analysis") or {}
    compensation = state.get("compensation_analysis") or {}
    skills = state.get("skills_analysis") or {}

    role = state.get("role", "Unknown")
    location = state.get("location", "Unknown")
    total_postings = state.get("total_postings", 0)

    salary_sample_size = compensation.get(
        "salary_sample_size",
        compensation.get("salary_disclosed_count", 0)
    )

    lines = [
        f"# Hiring Market Report: {role}",
        "",
        f"**Location:** {location}",
        f"**Postings analyzed:** {total_postings}",
        f"**Search period:** {state.get('date_range', 'Not specified')}",
        "",
        "## Executive Summary",
        "",
        brief.get("executive_summary", "No summary available."),
        "",
        "## 1. Demand Analysis",
        "",
        f"- Total postings: {demand.get('total_postings', 0)}",
        f"- Companies hiring: {demand.get('companies_hiring', 0)}",
        f"- Demand level: {demand.get('demand_level', 'Unknown')}",
        "",
        "## 2. Compensation Analysis",
        "",
        f"- Salary disclosures: {compensation.get('salary_disclosed_count', 0)}",
        f"- Missing salaries: {compensation.get('salary_missing_count', 0)}",
        f"- Disclosure rate: {compensation.get('disclosure_percentage', 0)}%",
        f"- Salary sample size: {salary_sample_size}",
        f"- Salary data reliability: {compensation.get('salary_reliability', 'Not assessed')}",
        ""
    ]

    if 0 < salary_sample_size < 5:
        lines.extend([
            "**Warning:** Salary data is based on fewer than "
            "5 observations and should not be treated as a "
            "reliable market estimate.",
            ""
        ])

    currency_groups = compensation.get("currency_groups", [])

    if currency_groups:
        for group in currency_groups:
            currency = group.get("currency", "Unknown")
            period = group.get("period") or "unspecified"
            median = group.get("median_salary")
            middle = group.get("middle_50_percent")
            salary_count = group.get("salary_count", 0)

            period_label = f"per {period}"

            lines.extend([
                f"### {currency} — {period}",
                f"- Postings with salary data: "
                f"{format_count(salary_count)}"
            ])

            if median is not None:
                lines.append(
                    f"- Median salary: {currency} {median:,.0f} "
                    f"{period_label}"
                )
            else:
                lines.append("- Median salary: Not available")

            if middle:
                lines.append(
                    f"- Middle 50% range: {currency} "
                    f"{middle['lower']:,.0f} – "
                    f"{middle['upper']:,.0f} {period_label}"
                )

            lines.append("")
    else:
        lines.extend([
            "- No valid salary data available.",
            ""
        ])

    lines.extend([
        "## 3. In-Demand Skills",
        ""
    ])

    top_skills = skills.get("top_skills", [])

    if top_skills:
        for item in top_skills:
            count = item.get("posting_count", 0)
            lines.append(
                f"- **{item.get('skill', 'Unknown')}**: "
                f"{format_count(count)} "
                f"({item.get('percentage', 0)}%)"
            )
    else:
        lines.append("- No skill data available.")

    lines.extend([
        "",
        "## 4. Key Market Insights",
        ""
    ])

    for insight in brief.get("key_insights", []):
        lines.extend([
            f"### {insight.get('category', 'Insight')}",
            insight.get("insight", ""),
            f"- Evidence: {insight.get('evidence', 'Not available')}",
            f"- Confidence: {insight.get('confidence', 'Not assessed')}",
            ""
        ])

    lines.extend([
        "## 5. Hiring Recommendations",
        ""
    ])

    recommendations = brief.get("hiring_recommendations", [])

    if recommendations:
        for item in recommendations:
            lines.extend([
                f"### {item.get('priority', 'Normal')} Priority",
                item.get('recommendation', ''),
                f"- Reason: {item.get('reason', 'Not provided')}",
                ""
            ])
    else:
        lines.extend([
            "- No recommendations available.",
            ""
        ])

    outlook = brief.get("hiring_outlook") or {}

    lines.extend([
        "## 6. Hiring Outlook",
        "",
        f"**Status:** {outlook.get('status', 'Unknown')}",
        "",
        outlook.get('explanation', 'No explanation available.'),
        "",
        "## 7. Data Limitations",
        ""
    ])

    limitations = deduplicate_limitations(
        brief.get("data_limitations", [])
    )

    if limitations:
        for limitation in limitations:
            lines.append(f"- {limitation}")
    else:
        lines.append("- No limitations recorded.")

    lines.extend([
        "",
        "---",
        "*Generated by Talent Market Scout Agent.*"
    ])

    return "\n".join(lines)
