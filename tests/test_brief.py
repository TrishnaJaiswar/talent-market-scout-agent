import pytest
from pydantic import ValidationError

from schemas.market_brief import (
    MarketBrief,
    MarketInsight,
    HiringRecommendation,
    HiringOutlook,
)


def test_valid_market_brief():
    brief = MarketBrief(
        role="AI Engineer",
        location="Mumbai",
        executive_summary="Demand for AI Engineers is moderate.",
        key_insights=[
            MarketInsight(
                category="Skills",
                insight="Python is frequently requested.",
                evidence="Found in 20 of 30 postings.",
                confidence="High",
            )
        ],
        hiring_recommendations=[
            HiringRecommendation(
                priority="High",
                recommendation="Prioritize Python skills.",
                reason="Python appears frequently in postings.",
            )
        ],
        hiring_outlook=HiringOutlook(
            status="Favourable",
            explanation="Based on the observed posting volume.",
        ),
        data_limitations=[],
    )

    assert brief.role == "AI Engineer"
    assert brief.location == "Mumbai"
    assert brief.hiring_outlook.status == "Favourable"


def test_invalid_hiring_outlook_is_rejected():
    with pytest.raises(ValidationError):
        HiringOutlook(
            status="Excellent",
            explanation="Invalid status.",
        )


def test_invalid_confidence_is_rejected():
    with pytest.raises(ValidationError):
        MarketInsight(
            category="Skills",
            insight="Python is popular.",
            evidence="Observed in postings.",
            confidence="Very High",
        )