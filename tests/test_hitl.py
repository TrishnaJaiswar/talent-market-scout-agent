from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command


def ask_clarification(state):
    answer = interrupt({
        "question": "What type of Engineer are you looking for?"
    })

    return {
        "role": answer["role"],
        "clarified": True
    }


def test_hitl_interrupt_and_resume():
    builder = StateGraph(dict)

    builder.add_node("clarify", ask_clarification)
    builder.add_edge(START, "clarify")
    builder.add_edge("clarify", END)

    graph = builder.compile(checkpointer=MemorySaver())

    config = {
        "configurable": {
            "thread_id": "hitl-test-001"
        }
    }

    initial_state = {
        "role": "Engineer",
        "clarified": False
    }

    first_result = graph.invoke(initial_state, config)

    assert "__interrupt__" in first_result
    assert first_result["__interrupt__"][0].value["question"] == (
        "What type of Engineer are you looking for?"
    )

    final_result = graph.invoke(
        Command(resume={"role": "AI Engineer"}),
        config
    )

    assert final_result["role"] == "AI Engineer"
    assert final_result["clarified"] is True