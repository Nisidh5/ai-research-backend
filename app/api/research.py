"""
API endpoints for research operations.

This module contains all API endpoints:
- POST /api/research - Create new research session
- GET /api/research/{research_id} - Get research status and results
- POST /api/research/{research_id}/continue - Continue existing research

All business logic is delegated to services/research_service.py
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.session import get_db, SessionLocal
from app.schemas.research import (
    ResearchRequest,
    ResearchResponse,
    ResearchStatusResponse,
    ContinueResearchRequest
)
from app.services.research_service import ResearchService

# API router for all research endpoints
router = APIRouter(prefix="/api/research", tags=["research"])


def _run_research_background(research_id: str):
    """
    Background task wrapper for running research.
    
    Creates a new DB session for the background task (SQLAlchemy sessions
    are not thread-safe and cannot be shared across request boundaries).
    All business logic is delegated to ResearchService.
    
    Args:
        research_id: Research session ID to run research for
    """
    # Create new DB session for background task
    # SQLAlchemy sessions tied to request context cannot be used in background tasks
    db = SessionLocal()
    try:
        service = ResearchService(db)
        session = service.get_research_session(research_id)
        if session:
            # Service layer handles all research execution logic
            service.run_research_and_save(session)
    finally:
        db.close()


def _continue_research_background(research_id: str, additional_query: str = None):
    """
    Background task wrapper for continuing research.
    
    Creates a new DB session for the background task (SQLAlchemy sessions
    are not thread-safe and cannot be shared across request boundaries).
    All business logic is delegated to ResearchService.
    
    Args:
        research_id: Research session ID to continue
        additional_query: Additional query context for continuation
    """
    # Create new DB session for background task
    # SQLAlchemy sessions tied to request context cannot be used in background tasks
    db = SessionLocal()
    try:
        service = ResearchService(db)
        session = service.get_research_session(research_id)
        if session:
            # Service layer handles all continuation business logic
            service.continue_research(session, additional_query)
    finally:
        db.close()


@router.post("", response_model=ResearchResponse, status_code=202)
async def create_research(
    request: ResearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    POST /api/research
    
    Create a new research session and start research in background.
    
    API layer ONLY: Creates DB entry and schedules BackgroundTasks.
    All business logic is in services/research_service.py.
    
    Returns research_id immediately without waiting for completion.
    Research runs asynchronously to prevent API blocking.
    """
    service = ResearchService(db)
    
    # Create research session (business logic in service layer)
    # If continue_from is provided, service handles the continuation logic
    try:
        session = service.create_research_session(
            query=request.query,
            continue_from=request.continue_from
        )
    except ValueError as e:
        # Convert service layer ValueError to HTTPException
        raise HTTPException(status_code=404, detail=str(e))
    
    # Schedule background task (non-blocking execution)
    # Pass research_id instead of session object (sessions are not thread-safe)
    # Background task creates its own DB session
    background_tasks.add_task(_run_research_background, session.research_id)
    
    return ResearchResponse(
        research_id=session.research_id,
        status=session.status,
        message="Research started. Use GET /api/research/{research_id} to check status."
    )


@router.get("/{research_id}", response_model=ResearchStatusResponse)
async def get_research(
    research_id: str,
    db: Session = Depends(get_db)
):
    """
    GET /api/research/{research_id}
    
    Get research results and status by research_id.
    
    API layer ONLY: Reads from database, no business logic.
    All data comes from database via service layer.
    
    Returns:
    - Current status (pending, running, completed, failed)
    - Research results (if completed): report, summary, reasoning, sources
    - Cost tracking: token usage and estimated cost
    - LangSmith trace ID (if tracing enabled)
    """
    service = ResearchService(db)
    session = service.get_research_session(research_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Research session not found")
    
    # Build response from database models
    # API layer only formats data - all business logic in service layer
    response_data = {
        "research_id": session.research_id,
        "status": session.status,
        "query": session.query,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
    }
    
    # Add results if available (only when status is completed)
    if session.summary:
        response_data["report"] = session.summary.report
        response_data["summary"] = session.summary.summary
        response_data["sources"] = session.summary.sources
    
    if session.reasoning:
        response_data["reasoning"] = session.reasoning.reasoning
    
    if session.cost:
        response_data["token_usage"] = {
            "total_tokens": session.cost.total_tokens,
            "prompt_tokens": session.cost.prompt_tokens,
            "completion_tokens": session.cost.completion_tokens
        }
        response_data["cost"] = session.cost.estimated_cost
    
    if session.langsmith_trace_id:
        response_data["trace_id"] = session.langsmith_trace_id
    
    return ResearchStatusResponse(**response_data)


@router.post("/{research_id}/continue", response_model=ResearchResponse, status_code=202)
async def continue_research(
    research_id: str,
    request: ContinueResearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    POST /api/research/{research_id}/continue
    
    Continue an existing research session with additional context.
    
    API layer ONLY: Validates session exists, schedules BackgroundTasks.
    All continuation logic is in services/research_service.py.
    
    Research continuation runs asynchronously in background.
    """
    service = ResearchService(db)
    session = service.get_research_session(research_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Research session not found")
    
    if session.status == "running":
        raise HTTPException(
            status_code=400,
            detail="Research is currently running. Please wait for completion."
        )
    
    # Schedule continuation task to background (non-blocking)
    # Pass research_id instead of session object (sessions are not thread-safe)
    # Background task creates its own DB session
    # Service layer handles all continuation business logic
    background_tasks.add_task(
        _continue_research_background,
        research_id,
        request.additional_query
    )
    
    return ResearchResponse(
        research_id=session.research_id,
        status="pending",
        message="Research continuation started. Use GET /api/research/{research_id} to check status."
    )

