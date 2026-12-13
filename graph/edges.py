
def route_after_clarity(state):
    """
    Decides whether clarification is required.
    """

    if state["needs_clarification"]:
        return "clarify"

    return "continue"


def route_after_postings(state):
    """
    Decides whether to broaden the search or proceed
    to market analysis.
    """

    total_postings = state.get("total_postings", 0)
    target_postings = state.get("target_postings", 50)
    retry_count = state.get("retry_count", 0)

    if total_postings >= target_postings:
        return "analyze"

    if retry_count >= 2:
        return "analyze"

    return "broaden"
