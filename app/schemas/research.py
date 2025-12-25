"""
Pydantic schemas for request/response validation.
"""
__all__ = [
    "ResearchRequest",
    "ResearchResponse",
    "ResearchStatusResponse",
    "ContinueResearchRequest",
    "TokenUsage",
    "CostInfo",
]

from datetime import datetime
from typing import Optional, List, Dict, Any
# Pydantic is an explicit dependency (see requirements.txt). The ignore hint
# suppresses editor warnings when the local tooling hasn't installed deps.
from pydantic import BaseModel, Field  # type: ignore[import]


class ResearchRequest(BaseModel):
    """Request schema for creating a new research session."""
    query: str = Field(..., description="Research query/question")
    continue_from: Optional[str] = Field(None, description="Optional research_id to continue from")


class ResearchResponse(BaseModel):
    """Response schema for research session creation."""
    research_id: str
    status: str
    message: str


class ResearchStatusResponse(BaseModel):
    """Response schema for research status and results."""
    research_id: str
    status: str
    query: str
    report: Optional[str] = None
    summary: Optional[str] = None
    reasoning: Optional[str] = None
    sources: Optional[List[Dict[str, Any]]] = None
    token_usage: Optional[Dict[str, int]] = None
    cost: Optional[float] = None
    trace_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ContinueResearchRequest(BaseModel):
    """Request schema for continuing research."""
    additional_query: Optional[str] = Field(None, description="Additional query to continue research")
    refine: Optional[bool] = Field(False, description="Whether to refine existing research")


class TokenUsage(BaseModel):
    """Token usage breakdown."""
    total_tokens: int
    prompt_tokens: int
    completion_tokens: int


class CostInfo(BaseModel):
    """Cost information."""
    estimated_cost: float
    token_usage: TokenUsage

