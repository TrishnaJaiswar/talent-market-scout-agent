
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class MarketInsight(BaseModel):
    category: str
    insight: str
    evidence: str
    confidence: Literal["High", "Medium", "Low", "Very Low"]


class HiringRecommendation(BaseModel):
    priority: Literal["High", "Medium", "Low"]
    recommendation: str
    reason: str


class HiringOutlook(BaseModel):
    status: Literal["Favourable", "Competitive", "Hard to fill", "Insufficient data"]
    explanation: str


class MarketBrief(BaseModel):
    role: str
    location: str
    executive_summary: str
    key_insights: List[MarketInsight] = Field(default_factory=list)
    hiring_recommendations: List[HiringRecommendation] = Field(default_factory=list)
    hiring_outlook: HiringOutlook
    data_limitations: List[str] = Field(default_factory=list)
