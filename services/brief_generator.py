
import json

from services.llm import get_llm
from schemas.market_brief import MarketBrief


def classify_hiring_outlook(state: dict) -> dict:
    """
    Classify observed posting-market conditions.
    Posting counts do not establish successful hiring outcomes.
    """

    demand = state.get("demand_analysis") or {}
    total = state.get("total_postings", 0)
    target = state.get("target_postings", 50)
    companies = demand.get("companies_hiring", 0)
    demand_level = demand.get("demand_level", "Unknown")

    if total < target or total == 0:
        return {
            "status": "Insufficient data",
            "explanation": (
                f"Only {total} postings were collected against a "
                f"target of {target}. There is insufficient evidence "
                "to classify the hiring market reliably."
            )
        }

    if companies == 0:
        return {
            "status": "Insufficient data",
            "explanation": "Employer information is unavailable."
        }

    if demand_level == "High":
        status = "Competitive"
        explanation = (
            f"{total} postings across {companies} employers indicate "
            "substantial observed posting activity. This does not "
            "confirm hiring outcomes or establish applicant competition."
        )
    elif demand_level == "Moderate":
        status = "Favourable"
        explanation = (
            f"{total} postings across {companies} employers indicate "
            "moderate observed posting activity. This classification "
            "does not establish hiring success or ease of recruitment."
        )
    elif demand_level == "Limited":
        status = "Hard to fill"
        explanation = (
            f"{total} postings across {companies} employers indicate "
            "limited observed posting activity. This does not establish "
            "that employers are struggling to fill positions."
        )
    else:
        status = "Insufficient data"
        explanation = (
            "The available demand classification is insufficient "
            "to determine market conditions."
        )

    return {
        "status": status,
        "explanation": explanation
    }


def build_skill_recommendations(
    skills_analysis: dict,
    total_postings: int,
    role: str = "Unknown",
    compensation: dict | None = None
) -> list[dict]:
    """
    Generate evidence-based job-description recommendations.
    Salary bands are included only for comparable, specified periods.
    """

    top_skills = skills_analysis.get("top_skills", [])

    valid_skills = [
        item for item in top_skills
        if item.get("skill")
        and item.get("posting_count", 0) > 0
    ]

    valid_skills.sort(
        key=lambda item: item["posting_count"],
        reverse=True
    )

    if not valid_skills or total_postings <= 0:
        return []

    # Include salary only when one comparable group has a
    # known currency, known period, and valid middle-50% range.
    salary_context = "Salary band: Not reliably available."

    compensation = compensation or {}
    groups = compensation.get("currency_groups", [])

    if len(groups) == 1:
        group = groups[0]
        period = group.get("period")
        currency = group.get("currency")
        middle = group.get("middle_50_percent")

        if (
            period not in (None, "", "unspecified")
            and currency
            and middle
            and middle.get("lower") is not None
            and middle.get("upper") is not None
        ):
            salary_context = (
                f"Observed middle-50% salary range: "
                f"{currency} {middle['lower']:,.0f}–"
                f"{middle['upper']:,.0f} per {period}. "
                "This is a descriptive sample range, not a guaranteed "
                "or recommended offer band."
            )

    recommendations = []

    groups_to_use = [
        ("High", valid_skills[:3]),
        ("Medium", valid_skills[3:6]),
        ("Low", valid_skills[6:9]),
    ]

    for priority, group in groups_to_use:
        if not group:
            continue

        skill_names = [item["skill"] for item in group]

        skill_details = [
            (
                f"{item['skill']} "
                f"({item['posting_count']} postings, "
                f"{item.get('percentage', 0)}%)"
            )
            for item in group
        ]

        recommendations.append({
            "priority": priority,
            "recommendation": (
                f"Suggested job title: {role}. "
                f"Consider highlighting these observed skills "
                f"in the job description: {', '.join(skill_names)}. "
                f"{salary_context}"
            ),
            "reason": (
                "Observed evidence: "
                + ", ".join(skill_details)
                + f". Counts are based on {total_postings} postings. "
                "Frequency indicates visibility in this sample, "
                "not a mandatory requirement."
            )
        })

    return recommendations


def build_key_insights(
    demand: dict,
    compensation: dict,
    skills: dict,
    total_postings: int,
    target_postings: int
) -> list[dict]:
    """Build evidence-based insights using collected market data."""

    insights = []

    companies = demand.get("companies_hiring", 0)

    if total_postings < target_postings:
        demand_confidence = "Low"
        demand_text = (
            f"Collected posting volume is below the target: "
            f"{total_postings} of {target_postings} postings."
        )
    else:
        demand_confidence = "Medium"
        demand_text = (
            f"Collected {total_postings} postings across "
            f"{companies} employers. This describes the collected "
            f"sample, not the entire market."
        )

    insights.append({
        "category": "Demand Volume",
        "insight": demand_text,
        "evidence": (
            f"{total_postings} postings collected; "
            f"{companies} distinct employers; "
            f"target: {target_postings}."
        ),
        "confidence": demand_confidence
    })

    salary_count = compensation.get("salary_sample_size", 0)
    salary_reliability = compensation.get(
        "salary_reliability", "Unavailable"
    )

    if salary_count == 0:
        compensation_text = (
            "No comparable salary observations are available."
        )
        compensation_confidence = "Low"
    elif salary_count < 5:
        compensation_text = (
            "Salary benchmarks are highly uncertain because "
            "very few comparable salary observations are available."
        )
        compensation_confidence = "Low"
    else:
        compensation_text = (
            f"Salary analysis is based on {salary_count} "
            f"comparable observations; reliability is "
            f"{salary_reliability.lower()}."
        )
        compensation_confidence = "Medium"

    insights.append({
        "category": "Compensation",
        "insight": compensation_text,
        "evidence": (
            f"{salary_count} comparable salary observations; "
            f"reliability: {salary_reliability}."
        ),
        "confidence": compensation_confidence
    })

    top_skills = skills.get("top_skills", [])

    if top_skills and total_postings > 0:
        observed = top_skills[:3]
        skill_names = ", ".join(
            f"{item['skill']} ({item['posting_count']})"
            for item in observed
        )

        skill_confidence = (
            "Medium" if total_postings >= target_postings else "Low"
        )

        skill_text = (
            f"The most frequently observed skills in this sample "
            f"are {skill_names}. Frequency does not establish "
            f"a mandatory requirement."
        )
    else:
        skill_text = "Insufficient skill data was collected."
        skill_confidence = "Low"

    insights.append({
        "category": "Skill Prevalence",
        "insight": skill_text,
        "evidence": (
            f"Based on {total_postings} collected postings."
        ),
        "confidence": skill_confidence
    })

    return insights


def build_executive_summary(
    role: str,
    location: str,
    total: int,
    target: int,
    companies: int,
    compensation: dict,
    skills: dict
) -> str:
    """Build a deterministic summary from collected evidence."""

    top_skills = skills.get("top_skills", [])[:5]

    skill_summary = ", ".join(
        item["skill"] for item in top_skills
    ) or "No frequently observed skills"

    salary_count = compensation.get("salary_sample_size", 0)
    reliability = compensation.get(
        "salary_reliability", "Unavailable"
    ).lower()

    if total < target:
        demand_summary = (
            f"The search collected {total} of {target} target "
            f"postings across {companies} employers. "
            "The sample is insufficient for a reliable "
            "market-wide demand conclusion."
        )
    else:
        demand_summary = (
            f"The search collected {total} postings across "
            f"{companies} employers. This reflects observed "
            "posting activity, not confirmed hires."
        )

    if salary_count == 0:
        salary_summary = (
            "No comparable salary observations were available."
        )
    elif salary_count == 1:
        salary_summary = (
            f"Only one comparable salary observation was available, "
            f"with {reliability} reliability."
        )
    else:
        salary_summary = (
            f"{salary_count} comparable salary observations were "
            f"available, with {reliability} reliability."
        )

    return (
        f"The {role} market sample for {location} contains "
        f"{total} collected postings. "
        f"{demand_summary} "
        f"{salary_summary} "
        f"The most frequently observed skills were {skill_summary}. "
        "Skill frequency reflects this sample and does not establish "
        "mandatory requirements."
    )



def generate_market_brief(state: dict) -> dict:
    """
    Generate an evidence-based hiring-market brief using
    programmatically calculated market statistics.
    """

    role = state.get("role", "Unknown")
    location = state.get("location", "Unknown")
    postings = state.get("postings", [])

    compensation = state.get("compensation_analysis") or {}
    currency_groups = compensation.get("currency_groups", [])
    demand = state.get("demand_analysis") or {}
    skills = state.get("skills_analysis") or {}

    market_data = {
        "role": role,
        "location": location,
        "total_postings": state.get("total_postings", len(postings)),
        "target_postings": state.get("target_postings", 50),
        "demand_analysis": demand,
        "compensation_analysis": compensation,
        "skills_analysis": skills,
        "data_sources": sorted({
            job.get("source", "unknown") for job in postings
        }),
        "data_types": sorted({
            job.get("data_type", "unknown") for job in postings
        }),
    }

    data_limitations = []

    target = state.get("target_postings", 50)
    total = market_data["total_postings"]
    companies = demand.get("companies_hiring", 0)

    if total < target:
        data_limitations.append(
            f"Collected {total} postings, below the target of {target}."
        )

    missing_salary = compensation.get("salary_missing_count", 0)

    if missing_salary:
        data_limitations.append(
            f"{missing_salary} postings did not disclose valid salary data."
        )

    salary_sample_size = compensation.get("salary_sample_size", 0)
    salary_reliability = compensation.get(
        "salary_reliability", "Not assessed"
    )

    if 0 < salary_sample_size < 5:
        data_limitations.append(
            f"Salary estimates are based on only "
            f"{salary_sample_size} comparable observation(s); "
            f"reliability is {salary_reliability.lower()}."
        )

    if len(currency_groups) > 1:
        groups = sorted({
            f"{group.get('currency', 'Unknown')}/"
            f"{group.get('period', 'unspecified')}"
            for group in currency_groups
        })

        data_limitations.append(
            "Multiple salary currency/period groups exist: "
            f"{', '.join(groups)}. Analyze them separately."
        )

    if any(
        group.get("period") in (None, "", "unspecified")
        for group in currency_groups
    ):
        data_limitations.append(
            "Some salary periods are unspecified. "
            "Do not assume annual or monthly compensation."
        )

    if "synthetic" in market_data["data_types"]:
        data_limitations.append(
            "The dataset contains synthetic test fixtures. "
            "Do not present them as real market evidence."
        )

    prompt = f"""
You are an expert talent-market research analyst.

Analyze the supplied job-market data and produce a structured brief.

REQUEST:
Role: {role}
Location: {location}

DATA:
{json.dumps(market_data, indent=2)}

DATA LIMITATIONS:
{json.dumps(data_limitations, indent=2)}

STRICT ANALYSIS RULES:

1. Use only supplied data. Never invent postings, salaries,
   companies, skills, or statistics.

2. Distinguish job postings from actual hires.
   Posting counts do not confirm successful hiring outcomes.

3. Interpret demand using posting volume and employer diversity.
   The collection target is not a hiring target.

4. Do not automatically label demand as favourable because
   collected postings exceed the target.

5. If evidence is insufficient, use "Insufficient data"
   for the hiring outlook.

6. Every market insight must include supporting evidence
   and an appropriate confidence level.

7. Distinguish frequently observed skills from skills
   required by most employers.

8. Never assume an unspecified salary period is annual or monthly.

9. Never combine salary values across different currencies
   or salary periods.

10. Mention data limitations and small samples.

11. A single snapshot cannot establish market growth,
    decline, acceleration, or historical trends.

12. Do not claim that high posting counts prove applicant
    competition, successful recruitment, or employer difficulty.

13. Avoid broad industry-wide conclusions from this dataset.

14. Keep the executive summary concise and evidence-based.

15. Base recommendations only on skills present in supplied data.
"""

    llm = get_llm()
    structured_llm = llm.with_structured_output(MarketBrief)

    llm_warning = None

    try:
        brief = structured_llm.invoke(prompt)
        result = brief.model_dump()

    except Exception:
        # Keep the workflow running if the provider returns
        # malformed structured output or a temporary error.
        result = MarketBrief(
            role=role,
            location=location,
            executive_summary="Deterministic market summary generated.",
            key_insights=[],
            hiring_recommendations=[],
            hiring_outlook={
                "status": "Insufficient data",
                "explanation": "Deterministic classification will be applied."
            },
            data_limitations=[]
        ).model_dump()

        llm_warning = (
            "LLM structured output was unavailable; "
            "deterministic market analysis was used."
        )

    # Normalize confidence labels.
    for insight in result.get("key_insights", []):
        if insight.get("confidence") == "Very Low":
            insight["confidence"] = "Low"

    # Python owns final hiring-outlook classification.
    result["hiring_outlook"] = classify_hiring_outlook(state)

    # Python owns the executive summary.
    result["executive_summary"] = build_executive_summary(
        role=role,
        location=location,
        total=total,
        target=target,
        companies=companies,
        compensation=compensation,
        skills=skills
    )

    # Generate recommendations only from observed posting skills.
    result["hiring_recommendations"] = build_skill_recommendations(
    skills_analysis=skills,
    total_postings=total,
    role=role,
    compensation=compensation
)
    # Generate market insights using collected evidence only.
    result["key_insights"] = build_key_insights(
        demand=demand,
        compensation=compensation,
        skills=skills,
        total_postings=total,
        target_postings=target
    )

    # Keep deterministic limitations authoritative.
    combined_limitations = data_limitations.copy()
    if llm_warning:
        combined_limitations.append(llm_warning)

    for limitation in result.get("data_limitations", []):
        if limitation not in combined_limitations:
            combined_limitations.append(limitation)

    result["data_limitations"] = combined_limitations

    return result
