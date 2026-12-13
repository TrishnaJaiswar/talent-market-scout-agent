from graph.edges import route_after_clarity, route_after_postings


def test_route_after_clarity_requires_clarification():
    state = {"needs_clarification": True}

    assert route_after_clarity(state) == "clarify"


def test_route_after_clarity_continues():
    state = {"needs_clarification": False}

    assert route_after_clarity(state) == "continue"


def test_route_after_postings_broadens_search():
    state = {
        "total_postings": 10,
        "target_postings": 50,
        "retry_count": 0,
    }

    assert route_after_postings(state) == "broaden"


def test_route_after_postings_analyzes_when_target_reached():
    state = {
        "total_postings": 50,
        "target_postings": 50,
        "retry_count": 0,
    }

    assert route_after_postings(state) == "analyze"


def test_route_after_postings_stops_after_max_retries():
    state = {
        "total_postings": 20,
        "target_postings": 50,
        "retry_count": 2,
    }

    assert route_after_postings(state) == "analyze"