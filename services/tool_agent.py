
from services.llm import get_llm
from tools.mock_jobs import search_mock_jobs


def get_tool_enabled_llm():
    llm = get_llm()

    # Make the job-search tool available to Groq.
    tools = [search_mock_jobs]

    llm_with_tools = llm.bind_tools(tools)

    return llm_with_tools


def test_tool_decision():

    llm = get_tool_enabled_llm()

    response = llm.invoke(
        """
        You are a Talent Market Scout Agent.

        The user wants to research Data Analyst jobs
        in Bangalore.

        Search for matching jobs using the
        search_mock_jobs tool before answering.

        Do not invent job postings.
        """
    )

    print("\nMODEL RESPONSE:")
    print(response.content)

    print("\nTOOL CALLS:")
    print(response.tool_calls)

    if not response.tool_calls:
        raise RuntimeError(
            "Groq did not request the job-search tool."
        )

    print("\nSUCCESS: Groq requested a tool call.")


if __name__ == "__main__":
    test_tool_decision()
