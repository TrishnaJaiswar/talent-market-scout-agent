
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.graph import StateGraph, START, END

from graph.nodes import (
    assess_clarity_node,
    search_ready_node,
    plan_search_node,
    collect_postings_node,
    deduplicate_postings_node,
    analyze_market_node,
    generate_market_brief_node,
    generate_markdown_report_node,
)
from graph.edges import route_after_clarity
from graph.state import TalentMarketState
from tools.mock_jobs import search_mock_jobs


def synthetic_search_agent(state):
    """Deterministic replacement for Groq + Adzuna."""
    result = search_mock_jobs.invoke({
        "roles": ["Data Analyst"],
        "location": state["location"],
    })

    return {
        "messages": [
            ToolMessage(
                content=result,
                tool_call_id="synthetic-search-001",
            )
        ]
    }


def build_test_graph():
    builder = StateGraph(TalentMarketState)

    builder.add_node("assess_clarity", assess_clarity_node)
    builder.add_node("search_ready", search_ready_node)
    builder.add_node("plan_search", plan_search_node)
    builder.add_node("search_agent", synthetic_search_agent)
    builder.add_node("collect_postings", collect_postings_node)
    builder.add_node("deduplicate_postings", deduplicate_postings_node)
    builder.add_node("analyze_market", analyze_market_node)
    builder.add_node("generate_market_brief", generate_market_brief_node)
    builder.add_node("generate_markdown_report", generate_markdown_report_node)

    builder.add_edge(START, "assess_clarity")

    builder.add_conditional_edges(
        "assess_clarity",
        route_after_clarity,
        {
            "clarify": END,
            "continue": "search_ready",
        },
    )

    builder.add_edge("search_ready", "plan_search")
    builder.add_edge("plan_search", "search_agent")
    builder.add_edge("search_agent", "collect_postings")
    builder.add_edge("collect_postings", "deduplicate_postings")
    builder.add_edge("deduplicate_postings", "analyze_market")
    builder.add_edge("analyze_market", "generate_market_brief")
    builder.add_edge("generate_market_brief", "generate_markdown_report")
    builder.add_edge("generate_markdown_report", END)

    return builder.compile()


def test_synthetic_end_to_end_workflow():
    graph = build_test_graph()

    initial_state = {
        "role": "Data Analyst",
        "location": "Bangalore",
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
        "processed_tool_call_ids": [],
        "demand_analysis": None,
        "compensation_analysis": None,
        "skills_analysis": None,
        "market_brief": None,
        "markdown_report": None,
        "run_notes": [],
        "errors": [],
        "messages": [],
    }

    result = graph.invoke(initial_state)

    assert result["total_postings"] == 3
    assert len(result["postings"]) == 3

    assert result["demand_analysis"]["total_postings"] == 3
    assert result["compensation_analysis"]["salary_disclosed_count"] == 2

    assert result["skills_analysis"]["total_postings"] == 3
    assert result["market_brief"] is not None

    assert "# Hiring Market Report: Data Analyst" in result["markdown_report"]
    assert "synthetic" in str(result["postings"]).lower()

    assert result["errors"] == []
