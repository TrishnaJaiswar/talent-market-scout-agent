
import re
import json
import uuid

from pathlib import Path

from langgraph.types import Command
from graph.workflow import graph


def create_initial_state(role, location):
    return {
        "role": role,
        "location": location,
        "seniority": None,
        "work_mode": None,
        "currency": "INR",
        "needs_clarification": False,
        "clarification_questions": [],
        "clarification_answers": None,
        "search_titles": [],
        "date_range": "last_30_days",
        "target_postings": 50,
        "postings": [],
        "total_postings": 0,
        "retry_count": 0,
        "demand_analysis": None,
        "compensation_analysis": None,
        "skills_analysis": None,
        "market_brief": None,
        "markdown_report": None,
        "run_notes": [],
        "errors": [],
        "messages": [],
        "processed_tool_call_ids": [],
    }


def save_outputs(result):
    samples_dir = Path("samples")
    samples_dir.mkdir(exist_ok=True)

    def slug(value):
        return re.sub(
            r"[^a-z0-9]+", "_", str(value).lower()
        ).strip("_")

    filename = (
        f"{slug(result.get('role', 'unknown'))}_"
        f"{slug(result.get('location', 'unknown'))}"
    )

    brief = result.get("market_brief") or {}

    # Preserve the complete run context, not only the market brief.
    sample_data = {
        "role": result.get("role"),
        "location": result.get("location"),
        "market_brief": brief,
        "run_metadata": {
            "postings_analyzed": result.get("total_postings", 0),
            "target_postings": result.get("target_postings", 50),
            "search_retries": result.get("retry_count", 0),
            "date_range": result.get("date_range"),
            "currency": (
                (result.get("compensation_analysis") or {}).get("currency")
                or result.get("currency")
            ),
            "search_titles": result.get("search_titles", []),
            "clarification_questions": result.get(
                "clarification_questions", []
            ),
            "clarification_answers": result.get(
                "clarification_answers"
            ),
            "run_notes": result.get("run_notes", []),
            "assumptions": brief.get("data_limitations", []),
            "errors": result.get("errors", []),
        },
    }

    json_path = samples_dir / f"{filename}.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(
            sample_data,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"\nJSON saved: {json_path}")

    report = result.get("markdown_report")

    if report:
        report_path = samples_dir / f"{filename}.md"

        with open(report_path, "w", encoding="utf-8") as file:
            file.write(report)

        print(f"Markdown report saved: {report_path}")


def display_results(result):
    print("\n" + "=" * 55)
    print("       TALENT MARKET SCOUT - FINAL RESULTS")
    print("=" * 55)

    brief = result.get("market_brief") or {}
    demand = result.get("demand_analysis") or {}
    compensation = result.get("compensation_analysis") or {}
    skills = result.get("skills_analysis") or {}

    print(f"\nRole: {result.get('role')}")
    print(f"Location: {result.get('location')}")
    print(f"Postings analyzed: {result.get('total_postings', 0)}")
    print(f"Search retries: {result.get('retry_count', 0)}")

    print("\n--- EXECUTIVE SUMMARY ---")
    print(brief.get("executive_summary", "Not available"))

    print("\n--- DEMAND ANALYSIS ---")
    print(f"Demand level: {demand.get('demand_level', 'Unknown')}")
    print(f"Companies hiring: {demand.get('companies_hiring', 0)}")

    print("\n--- COMPENSATION ANALYSIS ---")
    print(f"Median salary: {compensation.get('median_salary', 'N/A')}")
    print(
        f"Salary disclosures: "
        f"{compensation.get('salary_disclosed_count', 0)}"
    )
    print(
        f"Missing salaries: "
        f"{compensation.get('salary_missing_count', 0)}"
    )

    print("\n--- TOP SKILLS ---")
    for item in skills.get("top_skills", []):
        count = item["posting_count"]
        label = "posting" if count == 1 else "postings"

        print(
            f"{item['skill']}: "
            f"{count} {label} "
            f"({item['percentage']}%)"
        )

    outlook = brief.get("hiring_outlook", {})

    print("\n--- HIRING OUTLOOK ---")
    print(f"Status: {outlook.get('status', 'Unknown')}")
    print(outlook.get("explanation", ""))

    print("\n--- RECOMMENDATIONS ---")
    for item in brief.get("hiring_recommendations", []):
        print(f"\n[{item['priority']} Priority]")
        print(item["recommendation"])
        print(f"Reason: {item['reason']}")

    print("\n--- ERRORS ---")
    errors = result.get("errors", [])
    print(errors if errors else "No errors")

    print("\n--- MARKDOWN REPORT ---")
    print(result.get("markdown_report", "Report not generated"))

    print("\n" + "=" * 55)


def collect_clarification_answers(interrupts):
    answers = {}

    for interruption in interrupts:
        payload = interruption.value

        print("\nAGENT PAUSED FOR CLARIFICATION")
        print(payload.get("message", "More information is required."))

        questions = payload.get("questions", [])

        for question in questions:
            print(f"\nAgent: {question}")
            normalized = question.lower()

            if any(word in normalized for word in [
                "location", "city", "country", "where"
            ]):
                answers["location"] = input(
                    "Your answer (location): "
                ).strip()

            else:
                answers["discipline"] = input(
                    "Your answer (role/discipline): "
                ).strip()

    return answers


def main():
    print("\nStarting Talent Market Scout...\n")

    role = input(
        "Enter target job role [Data Scientist]: "
    ).strip() or "Data Scientist"

    location = input(
        "Enter target location [Mumbai, India]: "
    ).strip() or "Mumbai, India"

    initial_state = create_initial_state(
        role=role,
        location=location
    )

    # One unique thread per run. The same config is reused
    # when resuming an interrupted graph execution.
    config = {
        "configurable": {
            "thread_id": f"joveo-{uuid.uuid4().hex}"
        }
    }

    result = graph.invoke(initial_state, config=config)

    # Resume the same graph execution after clarification.
    while result.get("__interrupt__"):
        answers = collect_clarification_answers(
            result["__interrupt__"]
        )

        if not answers or not any(answers.values()):
            print("\nNo clarification answers provided. Stopping.")
            return

        print("\nResuming agent with your answers...\n")

        result = graph.invoke(
            Command(resume=answers),
            config=config
        )

    display_results(result)
    save_outputs(result)


if __name__ == "__main__":
    main()
