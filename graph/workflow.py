
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode, tools_condition
from tools.jobs_api import search_adzuna_jobs

from graph.state import TalentMarketState

from graph.nodes import (
    assess_clarity_node,
    clarify_request_node,
    search_ready_node,
    plan_search_node,
    search_agent_node,
    collect_postings_node,
    deduplicate_postings_node,
    analyze_market_node,
    broaden_search_node,
    generate_market_brief_node,
    generate_markdown_report_node
)

from graph.edges import (
    route_after_clarity,
    route_after_postings
)




def build_graph():

    builder = StateGraph(TalentMarketState)

    # 1. Register graph nodes
    builder.add_node("assess_clarity", assess_clarity_node)
    builder.add_node("clarify_request", clarify_request_node)
    builder.add_node("search_ready", search_ready_node)
    builder.add_node("plan_search", plan_search_node)
    builder.add_node("search_agent", search_agent_node)
    builder.add_node("tools", ToolNode([search_adzuna_jobs]))
    builder.add_node("collect_postings", collect_postings_node)
    builder.add_node("deduplicate_postings", deduplicate_postings_node)
    builder.add_node("broaden_search", broaden_search_node)
    builder.add_node("analyze_market", analyze_market_node)
    builder.add_node("generate_market_brief", generate_market_brief_node)
    builder.add_node("generate_markdown_report", generate_markdown_report_node)

    # 2. Starting point
    builder.add_edge(START, "assess_clarity")

    # 3. Clarity routing
    builder.add_conditional_edges(
        "assess_clarity",
        route_after_clarity,
        {
            "clarify": "clarify_request",
            "continue": "search_ready"
        }
    )

    # 4. Clarification and search planning
    builder.add_edge("clarify_request", "search_ready")
    builder.add_edge("search_ready", "plan_search")
    builder.add_edge("plan_search", "search_agent")

    # 5. Agent decides whether to call the search tool
    builder.add_conditional_edges(
        "search_agent",
        tools_condition,
        {
            "tools": "tools",
            END: "analyze_market"
        }
    )

    # 6. Execute tool and collect results
    builder.add_edge("tools", "collect_postings")
    builder.add_edge("collect_postings", "deduplicate_postings")

    # 7. Decide whether to broaden search or analyze
    builder.add_conditional_edges(
        "deduplicate_postings",
        route_after_postings,
        {
            "broaden": "broaden_search",
            "analyze": "analyze_market"
        }
    )

    # 8. Retry search with expanded titles
    builder.add_edge("broaden_search", "search_agent")

    # 9. Generate structured market brief
    builder.add_edge("analyze_market", "generate_market_brief")

    # 10. Generate Markdown report
    builder.add_edge("generate_market_brief", "generate_markdown_report")

    # 11. End workflow
    builder.add_edge("generate_markdown_report", END)

    # 12. Preserve state between interruptions
    memory = MemorySaver()

    return builder.compile(checkpointer=memory)


graph = build_graph()
