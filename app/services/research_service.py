"""
Research service layer - wraps langchain-ai/open_deep_research.

CRITICAL: open_deep_research is treated as a COMPLETE BLACK BOX.
- NO configuration of LLMs, tools, or models
- NO workflow construction or customization
- ONLY a single import and single function call with query string
- Zero internal assumptions about how it works

Key responsibilities:
- Execute research using open_deep_research (returns pure Python dict)
- Create and manage research sessions
- Handle research continuation
- Persist results to database

NO FastAPI code here - this is pure business logic.
"""
__all__ = ["ResearchService"]

import uuid
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.research import ResearchSession, ResearchSummary, ResearchReasoning, ResearchCost
from app.utils.cost import calculate_cost, extract_token_usage_from_response
from app.utils.tracing import get_trace_id_from_run


class ResearchService:
    """Service for managing research sessions using open_deep_research."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_research_session(self, query: str, continue_from: Optional[str] = None) -> ResearchSession:
        """
        Create a new research session.
        
        If continue_from is provided, validates the existing session exists.
        Business logic for continuation is handled here, not in API layer.
        
        Args:
            query: Research query
            continue_from: Optional research_id to continue from
        
        Returns:
            ResearchSession object
        
        Raises:
            ValueError: If continue_from session doesn't exist
        """
        # If continuing from existing research, validate it exists
        if continue_from:
            existing_session = self.get_research_session(continue_from)
            if not existing_session:
                raise ValueError(f"Research session {continue_from} not found")
            # Use existing session's query as base for continuation
            query = f"{existing_session.query}\n\nAdditional context: {query}"
        
        research_id = str(uuid.uuid4())
        
        session = ResearchSession(
            research_id=research_id,
            query=query,
            status="pending"
        )
        
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        
        return session
    
    def get_research_session(self, research_id: str) -> Optional[ResearchSession]:
        """
        Get research session by research_id.
        
        Args:
            research_id: Research session ID
        
        Returns:
            ResearchSession or None if not found
        """
        return self.db.query(ResearchSession).filter(
            ResearchSession.research_id == research_id
        ).first()
    
    def update_session_status(self, session: ResearchSession, status: str):
        """
        Update research session status.
        
        Args:
            session: ResearchSession object
            status: New status
        """
        session.status = status
        from datetime import datetime
        session.updated_at = datetime.utcnow()
        self.db.commit()
    
    def save_research_results(
        self,
        session: ResearchSession,
        report: Optional[str] = None,
        summary: Optional[str] = None,
        reasoning: Optional[str] = None,
        sources: Optional[list] = None,
        token_usage: Optional[Dict[str, int]] = None,
        trace_id: Optional[str] = None
    ):
        """
        Save research results to database.
        
        Persists all research outputs:
        - report: Full research report
        - summary: Research summary
        - reasoning: Research reasoning and steps
        - sources: List of source documents
        - token_usage: Token usage for cost tracking
        - trace_id: LangSmith trace ID for monitoring
        
        Args:
            session: ResearchSession object
            report: Research report text
            summary: Research summary
            reasoning: Research reasoning
            sources: List of sources (as dicts with title, url, etc.)
            token_usage: Token usage dictionary with prompt_tokens, completion_tokens, total_tokens
            trace_id: LangSmith trace ID
        """
        # Update session
        if trace_id:
            session.langsmith_trace_id = trace_id
        
        # Save or update summary
        if session.summary:
            summary_obj = session.summary
        else:
            summary_obj = ResearchSummary(session_id=session.id)
            self.db.add(summary_obj)
        
        summary_obj.report = report
        summary_obj.summary = summary
        summary_obj.sources = sources
        
        # Save or update reasoning
        if session.reasoning:
            reasoning_obj = session.reasoning
        else:
            reasoning_obj = ResearchReasoning(session_id=session.id)
            self.db.add(reasoning_obj)
        
        reasoning_obj.reasoning = reasoning
        
        # Save or update cost
        if token_usage:
            if session.cost:
                cost_obj = session.cost
            else:
                cost_obj = ResearchCost(session_id=session.id)
                self.db.add(cost_obj)
            
            cost_obj.prompt_tokens = token_usage.get("prompt_tokens", 0)
            cost_obj.completion_tokens = token_usage.get("completion_tokens", 0)
            cost_obj.total_tokens = token_usage.get("total_tokens", 0)
            
            # Calculate cost (using default model estimate)
            cost_obj.estimated_cost = calculate_cost(
                cost_obj.prompt_tokens,
                cost_obj.completion_tokens
            )
        
        self.db.commit()
        self.db.refresh(session)
    
    def run_research(self, query: str) -> Dict[str, Any]:
        """
        Execute research using open_deep_research as a complete black box.
        
        CRITICAL BLACK BOX USAGE:
        - NO LLM configuration (ChatOpenAI, models, temperature)
        - NO tool initialization (TavilySearchResults)
        - NO workflow construction (DeepResearchWorkflow)
        - ONLY a single import and single function call
        - Pass ONLY the query string - zero internal assumptions
        
        Args:
            query: Research query string (ONLY input to black box)
        
        Returns:
            Pure Python dict with:
            - report: Final research report
            - summary: Research summary
            - reasoning: Research reasoning
            - sources: List of sources
            - token_usage: Dict with prompt_tokens, completion_tokens, total_tokens
            - trace_id: LangSmith trace ID (if available)
        
        Raises:
            ImportError: If open_deep_research is not installed
            Exception: If research execution fails
        """
        # Import open_deep_research - treat as complete black box
        # Try simplest possible import first (function-level)
        try:
            from langchain_experimental.open_deep_research import run as open_deep_research_run
        except ImportError:
            # Fallback: try module import and access run function
            try:
                import langchain_experimental.open_deep_research as open_deep_research
                open_deep_research_run = getattr(open_deep_research, "run", None)
                if open_deep_research_run is None:
                    raise ImportError("open_deep_research.run not found")
            except (ImportError, AttributeError):
                raise ImportError(
                    "open_deep_research not found. Install with: "
                    "pip install langchain-experimental"
                )
        
        # Execute research - BLACK BOX: pass ONLY query string
        # NO configuration, NO tools, NO models, NO temperature settings
        # Complete black box usage - zero internal assumptions
        result = open_deep_research_run(query)
        
        # Extract results from black box output (defensive extraction)
        # We don't know the exact output format, so extract defensively
        report = self._extract_field(result, "report")
        summary = self._extract_field(result, "summary")
        reasoning = self._extract_field(result, "reasoning")
        sources = self._extract_field(result, "sources") or []
        
        # Extract token usage from metadata (real usage, not hardcoded)
        token_usage = self._extract_token_usage(result)
        
        # Extract LangSmith trace ID from metadata
        trace_id = self._extract_trace_id(result)
        
        # Return pure Python dict (NO FastAPI objects)
        return {
            "report": report,
            "summary": summary,
            "reasoning": reasoning,
            "sources": sources if isinstance(sources, list) else [],
            "token_usage": token_usage,
            "trace_id": trace_id
        }
    
    def run_research_and_save(self, session: ResearchSession):
        """
        Execute research and persist results to database.
        
        This method calls run_research() and then saves results.
        Separated for clarity: research execution vs persistence.
        
        Args:
            session: ResearchSession object to run research for
        
        Returns:
            None (results are persisted to database)
        """
        try:
            self.update_session_status(session, "running")
            
            # Execute research - returns pure Python dict
            results = self.run_research(session.query)
            
            # Persist all results to database
            self.save_research_results(
                session=session,
                report=results.get("report"),
                summary=results.get("summary"),
                reasoning=results.get("reasoning"),
                sources=results.get("sources", []),
                token_usage=results.get("token_usage"),
                trace_id=results.get("trace_id")
            )
            
            self.update_session_status(session, "completed")
            
        except Exception as e:
            self.update_session_status(session, "failed")
            # Log error for debugging
            print(f"Research failed for session {session.research_id}: {str(e)}")
            raise
    
    def _extract_field(self, result: Any, field_name: str) -> Optional[Any]:
        """
        Extract a field from black box output (defensive extraction).
        
        Since open_deep_research is a black box, we don't know the exact output format.
        Extract fields defensively using dict/attribute checks.
        
        Args:
            result: Black box result object (unknown format)
            field_name: Name of field to extract
        
        Returns:
            Field value or None (safe extraction)
        """
        # Defensive extraction - handle unknown output format
        if hasattr(result, field_name):
            return getattr(result, field_name)
        elif isinstance(result, dict):
            return result.get(field_name)
        return None
    
    def _extract_token_usage(self, result: Any) -> Optional[Dict[str, int]]:
        """
        Extract token usage from black box output metadata.
        
        Since open_deep_research is a black box, we extract token usage defensively.
        Extracts REAL token usage from metadata, not hardcoded values.
        Uses utils/cost.py to handle various response formats.
        
        Args:
            result: Black box result object (unknown format)
        
        Returns:
            Dictionary with prompt_tokens, completion_tokens, total_tokens or None
        """
        # Extract from metadata using utility function (defensive extraction)
        # This gets REAL usage from the black box, not hardcoded
        return extract_token_usage_from_response(result)
    
    def _extract_trace_id(self, result: Any) -> Optional[str]:
        """
        Extract LangSmith trace ID from black box output.
        
        Since open_deep_research is a black box, we extract trace ID defensively.
        Handles multiple possible formats from the unknown output structure.
        
        Args:
            result: Black box result object (unknown format)
        
        Returns:
            Trace ID string or None (safe extraction)
        """
        # Defensive extraction - handle unknown output format
        if hasattr(result, "run_id"):
            return get_trace_id_from_run(result)
        elif hasattr(result, "trace_id"):
            return str(result.trace_id)
        elif isinstance(result, dict):
            return result.get("run_id") or result.get("trace_id")
        return None
    
    def continue_research(self, session: ResearchSession, additional_query: Optional[str] = None):
        """
        Continue existing research session with additional context.
        
        Combines original query with additional query and runs research again.
        Uses open_deep_research as complete black box - pass ONLY combined query.
        NO custom continuation logic - just query construction.
        
        Args:
            session: Existing ResearchSession
            additional_query: Additional query to continue research
        """
        # Combine original query with additional query if provided
        # This is just query construction - all research logic is in black box
        if additional_query:
            combined_query = f"{session.query}\n\nAdditional context: {additional_query}"
        else:
            combined_query = session.query
        
        # Update query and reset status
        session.query = combined_query
        session.status = "pending"
        
        self.db.commit()
        
        # Run research again using open_deep_research (complete black box)
        # Pass ONLY the combined query - zero configuration or customization
        self.run_research_and_save(session)

