
import json
import ast

from langgraph.types import interrupt
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from services.search_planner import generate_search_titles
from services.llm import get_llm
from tools.jobs_api import search_adzuna_jobs
from services.deduplication import deduplicate_jobs
from services.market_analyzer import analyze_market_in_batches
from services.brief_generator import generate_market_brief
from services.report_generator import generate_markdown_report


def assess_clarity_node(state):
    """
    Checks whether the hiring request has enough
    information to perform a meaningful job search.
    """

    role = state.get("role", "").strip()
    location = state.get("location", "").strip()

    questions = []

    if not role:
        questions.append("Which job role are you hiring for?")

    if not location:
        questions.append("Which city or region should we search?")

    ambiguous_roles = [
        "engineer",
        "developer",
        "analyst",
        "designer"
    ]

    if role.lower() in ambiguous_roles:
        questions.append(
            f"What type of {role} are you looking for?"
        )

    needs_clarification = len(questions) > 0

    return {
        "needs_clarification": needs_clarification,
        "clarification_questions": questions
    }


def clarify_request_node(state):
    """
    Pauses the graph and waits for user answers.
    """

    answers = interrupt({
        "message": "Your hiring request needs clarification.",
        "questions": state["clarification_questions"]
    })

    updated_role = state["role"]

    if answers.get("discipline"):
        updated_role = answers["discipline"]

    updated_location = state["location"]

    if answers.get("location"):
        updated_location = answers["location"]

    return {
        "role": updated_role,
        "location": updated_location,
        "clarification_answers": answers,
        "needs_clarification": False
    }


def search_ready_node(state):
    """
    Confirms that the request is ready for search planning.
    """

    return {
        "run_notes": state.get("run_notes", [])
        + ["Hiring request passed the clarity check."]
    }


def plan_search_node(state):
    titles = generate_search_titles(state["role"])

    return {
        "search_titles": titles,
        "run_notes": state.get("run_notes", [])
        + [f"Generated {len(titles)} job-title search variations."]
    }


def search_agent_node(state):
    """
    Uses Groq to search with the latest expanded title list.
    """

    llm = get_llm()
    llm_with_tools = llm.bind_tools([search_adzuna_jobs])
    retry_count = state.get("retry_count", 0)

    system_message = SystemMessage(
        content="""
        You are a Talent Market Scout Agent.

        Search using the available Adzuna API tool.
        Never invent job postings.
        Use only real records returned by the API.
        Clearly identify the source as Adzuna.

        You MUST use every role provided in the latest
        human message in the roles argument.

        Do not reuse old search arguments.
        """
    )

    human_message = HumanMessage(
        content=f"""
        Search for job postings.

        Role: {state['role']}
        Location: {state['location']}

        Current search titles:
        {state['search_titles']}

        Retry number: {retry_count}

        Pass every current search title to the search tool.
        """
    )

    response = llm_with_tools.invoke(
        [system_message, human_message]
    )

    return {
        "messages": [response],
        "run_notes": state.get("run_notes", []) + [
            f"Groq initiated search attempt {retry_count + 1}."
        ]
    }


def collect_postings_node(state):
    """
    Extracts job records from unprocessed tool responses.
    Processes each tool_call_id only once.
    """

    messages = state.get("messages", [])

    processed_ids = set(
        state.get("processed_tool_call_ids", [])
    )

    tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
        and message.tool_call_id
        and message.tool_call_id not in processed_ids
    ]

    if not tool_messages:
        return {}

    all_postings = list(state.get("postings", []))

    existing_ids = {
        str(job.get("id")).strip()
        for job in all_postings
        if job.get("id") is not None
        and str(job.get("id")).strip()
    }

    run_notes = list(state.get("run_notes", []))
    errors = list(state.get("errors", []))

    total_new = 0
    sources = set()
    data_types = set()

    for tool_message in tool_messages:
        processed_ids.add(tool_message.tool_call_id)

        try:
            content = tool_message.content

            if isinstance(content, dict):
                result = content

            elif isinstance(content, str):
                try:
                    result = json.loads(content)
                except json.JSONDecodeError:
                    result = ast.literal_eval(content)

            else:
                raise ValueError("Unexpected tool response format.")

            if not isinstance(result, dict):
                raise ValueError("Tool response must be a dictionary.")

            if result.get("error"):
                error_message = str(result["error"])

                errors.append(error_message)
                run_notes.append(
                    f"Job search failed: {error_message}"
                )

                sources.add(str(result.get("source", "Unknown")))
                data_types.add(str(result.get("data_type", "unknown")))

                continue

            new_postings = result.get("jobs", [])

            if not isinstance(new_postings, list):
                raise ValueError("Job records must be a list.")

            for job in new_postings:
                if not isinstance(job, dict):
                    continue

                job_id = job.get("id")

                if job_id is not None and str(job_id).strip():
                    normalized_id = str(job_id).strip()

                    if normalized_id in existing_ids:
                        continue

                    existing_ids.add(normalized_id)

                all_postings.append(job)
                total_new += 1

            sources.add(str(result.get("source", "Unknown")))
            data_types.add(str(result.get("data_type", "unknown")))

        except (
            json.JSONDecodeError,
            SyntaxError,
            ValueError,
            TypeError,
            AttributeError
        ) as error:
            errors.append(
                f"Could not parse a job-search result: {error}"
            )

    run_notes.extend([
        f"Collected {total_new} new postings.",
        f"Total collected postings: {len(all_postings)}.",
        f"Data sources: {', '.join(sorted(sources)) or 'Unknown'}.",
        f"Data types: {', '.join(sorted(data_types)) or 'Unknown'}."
    ])

    return {
        "postings": all_postings,
        "total_postings": len(all_postings),
        "run_notes": run_notes,
        "errors": errors,
        "processed_tool_call_ids": sorted(processed_ids)
    }


def deduplicate_postings_node(state):
    jobs = state.get("postings", [])

    unique_jobs = deduplicate_jobs(jobs)

    removed_count = len(jobs) - len(unique_jobs)

    return {
        "postings": unique_jobs,
        "total_postings": len(unique_jobs),
        "run_notes": state.get("run_notes", []) + [
            f"Deduplication completed: removed {removed_count} duplicate postings.",
            f"Unique postings remaining: {len(unique_jobs)}."
        ]
    }


def analyze_market_node(state):
    """
    Analyzes deduplicated postings in batches of 200
    and merges demand, compensation, and skills results.
    """

    jobs = state.get("postings", [])

    analysis = analyze_market_in_batches(jobs)

    return {
        "demand_analysis": analysis["demand_analysis"],
        "compensation_analysis": analysis["compensation_analysis"],
        "skills_analysis": analysis["skills_analysis"],
        "run_notes": state.get("run_notes", []) + [
            f"Market analysis completed using {analysis['batch_count']} batch(es).",
            f"Batch size: {analysis['batch_size']} postings.",
            "Demand, compensation, and skills analysis merged successfully."
        ]
    }


def broaden_search_node(state):
    """
    Broadens the search when the number of collected
    postings is below the target.
    """

    retry_count = state.get("retry_count", 0)

    if retry_count >= 2:
        return {
            "run_notes": state.get("run_notes", []) + [
                "Maximum search retries reached."
            ]
        }

    retry_count += 1

    current_titles = state.get("search_titles", [])

    expanded_titles = list(current_titles)

    if retry_count == 1:
        expanded_titles.extend([
            f"Junior {state['role']}",
            f"Senior {state['role']}",
            f"{state['role']} Specialist"
        ])

    elif retry_count == 2:
        expanded_titles.extend([
            f"{state['role']} Associate",
            f"{state['role']} Consultant",
            f"{state['role']} Professional"
        ])

    expanded_titles = list(dict.fromkeys(expanded_titles))

    return {
        "search_titles": expanded_titles,
        "retry_count": retry_count,
        "run_notes": state.get("run_notes", []) + [
            f"Search broadened. Retry {retry_count}/2.",
            f"Expanded search to {len(expanded_titles)} title variations."
        ]
    }


def generate_market_brief_node(state):
    brief = generate_market_brief(state)

    return {
        "market_brief": brief,
        "run_notes": state.get("run_notes", []) + [
            "Structured market brief generated successfully."
        ]
    }


def generate_markdown_report_node(state):
    report = generate_markdown_report(state)

    return {
        "markdown_report": report,
        "run_notes": state.get("run_notes", []) + [
            "Markdown market report generated successfully."
        ]
    }
