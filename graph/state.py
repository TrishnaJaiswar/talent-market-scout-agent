
from typing import TypedDict, Optional, List, Dict, Any, Annotated
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class TalentMarketState(TypedDict):
    # 1. Original hiring request
    role: str
    location: str
    seniority: Optional[str]
    work_mode: Optional[str]
    currency: str

    # 2. Human-in-the-loop
    needs_clarification: bool
    clarification_questions: List[str]
    clarification_answers: Optional[Dict[str, Any]]

    # 3. Search planning
    search_titles: List[str]
    date_range: str
    target_postings: int

    # 4. Job collection
    postings: List[Dict[str, Any]]
    total_postings: int
    retry_count: int
    processed_tool_call_ids: List[str]

    # 5. Market analysis
    demand_analysis: Optional[Dict[str, Any]]
    compensation_analysis: Optional[Dict[str, Any]]
    skills_analysis: Optional[Dict[str, Any]]

    # 6. Final output
    market_brief: Optional[Dict[str, Any]]
    markdown_report: Optional[str]

    # 7. Execution notes
    run_notes: List[str]
    errors: List[str]

    # 8. LLM and tool communication history
    messages: Annotated[List[AnyMessage], add_messages]
