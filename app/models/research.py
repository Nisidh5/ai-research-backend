"""
Database models for research sessions and related data.

This module defines all SQLAlchemy models:
- ResearchSession: Main research session with status and metadata
- ResearchSummary: Stores report, summary, and sources
- ResearchReasoning: Stores reasoning and intermediate steps
- ResearchCost: Tracks token usage and estimated costs

All models use Base from this module (declarative_base).
"""
__all__ = [
    "Base",
    "ResearchSession",
    "ResearchSummary",
    "ResearchReasoning",
    "ResearchCost",
]

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

# Declarative base for all models
# This is imported in db/session.py for table creation
Base = declarative_base()


class ResearchSession(Base):
    """
    Main research session model.
    
    Tracks the lifecycle of a research session:
    - research_id: Unique UUID for API identification
    - query: Research query/question
    - status: Current status (pending, running, completed, failed)
    - langsmith_trace_id: LangSmith trace ID for monitoring
    - Relationships: One-to-one with Summary, Reasoning, and Cost
    """
    __tablename__ = "research_sessions"

    id = Column(Integer, primary_key=True, index=True)
    research_id = Column(String, unique=True, index=True, nullable=False)
    query = Column(Text, nullable=False)
    status = Column(String, default="pending")  # pending, running, completed, failed
    langsmith_trace_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # One-to-one relationships with related data
    summary = relationship("ResearchSummary", back_populates="session", uselist=False, cascade="all, delete-orphan")
    reasoning = relationship("ResearchReasoning", back_populates="session", uselist=False, cascade="all, delete-orphan")
    cost = relationship("ResearchCost", back_populates="session", uselist=False, cascade="all, delete-orphan")


class ResearchSummary(Base):
    """
    Research summary and report content.
    
    Stores the main research outputs:
    - report: Full research report text
    - summary: Condensed research summary
    - sources: List of source documents (stored as JSON)
    
    One-to-one relationship with ResearchSession.
    """
    __tablename__ = "research_summaries"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("research_sessions.id"), nullable=False)
    report = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    sources = Column(JSON, nullable=True)  # Store sources as JSON array: [{"title": "...", "url": "..."}]
    created_at = Column(DateTime, default=datetime.utcnow)

    # One-to-one relationship with ResearchSession
    session = relationship("ResearchSession", back_populates="summary")


class ResearchReasoning(Base):
    """
    Research reasoning and intermediate steps.
    
    Stores the reasoning process:
    - reasoning: Research reasoning text
    - intermediate_steps: Intermediate research steps (stored as JSON)
    
    One-to-one relationship with ResearchSession.
    """
    __tablename__ = "research_reasoning"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("research_sessions.id"), nullable=False)
    reasoning = Column(Text, nullable=True)
    intermediate_steps = Column(JSON, nullable=True)  # Store intermediate steps as JSON
    created_at = Column(DateTime, default=datetime.utcnow)

    # One-to-one relationship with ResearchSession
    session = relationship("ResearchSession", back_populates="reasoning")


class ResearchCost(Base):
    """
    Cost and token usage tracking.
    
    Tracks LLM usage and costs:
    - total_tokens: Total tokens used
    - prompt_tokens: Input/prompt tokens
    - completion_tokens: Output/completion tokens
    - estimated_cost: Estimated cost in USD (calculated by utils/cost.py)
    
    One-to-one relationship with ResearchSession.
    """
    __tablename__ = "research_costs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("research_sessions.id"), nullable=False)
    total_tokens = Column(Integer, default=0)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    estimated_cost = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # One-to-one relationship with ResearchSession
    session = relationship("ResearchSession", back_populates="cost")

