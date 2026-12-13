
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import SystemMessage

from services.llm import get_llm
from tools.mock_jobs import search_mock_jobs


tools = [search_mock_jobs]

llm = get_llm().bind_tools(tools)


def call_model(state: MessagesState):

    system_message = SystemMessage(
        content="""
        You are a Talent Market Scout Agent.

        Help users research job markets.

        Use search_mock_jobs when job data is required.
        Never invent job postings.
        Clearly identify synthetic test data.
        Summarize the results accurately.
        """
    )

    response = llm.invoke(
        [system_message] + state["messages"]
    )

    return {"messages": [response]}


builder = StateGraph(MessagesState)

builder.add_node("agent", call_model)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")

builder.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "tools",
        END: END
    }
)

builder.add_edge("tools", "agent")

tool_graph = builder.compile()
