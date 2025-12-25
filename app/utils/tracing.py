"""
LangSmith tracing utilities.

CRITICAL: Never crashes app if LangSmith is missing or misconfigured.
All operations are wrapped in try-except to ensure graceful degradation.
"""
import os
from typing import Optional, Any


def setup_langsmith_tracing():
    """
    Configure LangSmith tracing globally.
    Reads configuration from environment variables.
    
    CRITICAL: Never crashes if LangSmith is missing or misconfigured.
    Returns False on any error, allowing app to continue without tracing.
    
    Returns:
        True if tracing enabled, False otherwise (never raises exception)
    """
    try:
        # LangSmith configuration via environment variables
        # These should be set in .env file
        langsmith_api_key = os.getenv("LANGSMITH_API_KEY")
        langsmith_project = os.getenv("LANGSMITH_PROJECT", "deep-research-backend")
        langsmith_endpoint = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
        
        if langsmith_api_key:
            # Enable tracing only if API key exists
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            os.environ["LANGCHAIN_ENDPOINT"] = langsmith_endpoint
            os.environ["LANGCHAIN_API_KEY"] = langsmith_api_key
            os.environ["LANGCHAIN_PROJECT"] = langsmith_project
            return True
        else:
            # Tracing disabled if no API key provided (not an error)
            os.environ["LANGCHAIN_TRACING_V2"] = "false"
            return False
    except Exception as e:
        # Never crash app if LangSmith setup fails
        # Log error but continue without tracing
        print(f"Warning: LangSmith tracing setup failed: {str(e)}. Continuing without tracing.")
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
        return False


def get_trace_id_from_run(run: Optional[Any] = None) -> Optional[str]:
    """
    Extract trace ID from LangChain run object.
    
    CRITICAL: Never crashes if trace ID extraction fails.
    Returns None on any error, allowing app to continue.
    
    Args:
        run: LangChain run object (optional)
    
    Returns:
        Trace ID string or None (never raises exception)
    """
    try:
        if run is None:
            return None
        
        # Try to extract trace ID from various possible formats
        # Handle multiple formats to be robust
        if hasattr(run, "id"):
            return str(run.id)
        elif hasattr(run, "trace_id"):
            return str(run.trace_id)
        elif isinstance(run, dict):
            return run.get("id") or run.get("trace_id")
        
        return None
    except Exception:
        # Never crash if trace ID extraction fails
        # Return None to allow app to continue without trace ID
        return None

