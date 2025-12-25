"""
FastAPI main application entry point.

This module only creates the FastAPI app and includes routers.
No business logic should be here - all business logic belongs in services/.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.db.session import init_db
from app.utils.tracing import setup_langsmith_tracing
from app.api.research import router as research_router

# Load environment variables from .env file (if exists)
# This allows using .env file for local development
# In production, set environment variables directly
load_dotenv()

# Initialize LangSmith tracing (setup only, no business logic)
setup_langsmith_tracing()

# Create FastAPI app instance
# This is the only place where FastAPI app is created
app = FastAPI(
    title="AI Research Backend",
    description="Backend API for deep research using LangChain's open_deep_research",
    version="1.0.0"
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all API routers
# All endpoints are defined in api/ modules
app.include_router(research_router)


@app.get("/health")
async def health():
    """
    GET /health
    
    Simple health check endpoint for uptime monitoring.
    No database access, no business logic - just returns status.
    """
    return {"status": "ok"}


@app.on_event("startup")
async def startup_event():
    """
    Initialize database on application startup.
    This is infrastructure setup, not business logic.
    """
    init_db()

