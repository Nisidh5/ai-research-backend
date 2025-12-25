# AI Research Backend

A Python backend that wraps and extends LangChain's existing deep research engine (`open_deep_research`) without rewriting its core logic. This project focuses on providing APIs, persistence, continuation, cost tracking, and tracing capabilities.

## Architecture

The project follows **clean backend architecture** with strict separation of concerns. Each layer has a single responsibility:

```
ai-research-backend/
 ├── app/
 │   ├── main.py                 # FastAPI app creation ONLY (no business logic)
 │   ├── api/
 │   │   └── research.py         # API endpoints: POST /api/research, GET /api/research/{id}, POST /api/research/{id}/continue
 │   ├── services/
 │   │   └── research_service.py # Business logic: wraps langchain-ai/open_deep_research, returns data structures
 │   ├── models/
 │   │   └── research.py         # SQLAlchemy models: ResearchSession, ResearchSummary, ResearchReasoning, ResearchCost
 │   ├── schemas/
 │   │   └── research.py         # Pydantic schemas: request/response validation
 │   ├── db/
 │   │   └── session.py         # Database: engine, Base, SessionLocal, get_db dependency
 │   └── utils/
 │       ├── cost.py            # Cost calculation: token usage → USD cost
 │       └── tracing.py         # LangSmith setup: trace_id extraction
 ├── .env                        # Environment variables (no hard-coded keys)
 ├── requirements.txt            # Python dependencies
 └── README.md                   # This file
```

### Layer Responsibilities

1. **main.py**: Creates FastAPI app, includes routers, sets up middleware. No business logic.
2. **api/research.py**: Handles HTTP requests/responses, validation, delegates to services.
3. **services/research_service.py**: Business logic only. Wraps `open_deep_research`, returns pure data (report, summary, reasoning, sources, token usage).
4. **models/research.py**: Database models with relationships. No business logic.
5. **db/session.py**: SQLAlchemy engine, Base, SessionLocal. Database connection management.
6. **utils/**: Reusable utilities (cost calculation, tracing setup). No dependencies on FastAPI or services.

## Features

1. **Non-blocking Research Execution**: Research runs asynchronously in the background using FastAPI BackgroundTasks
2. **Persistence**: All research sessions, results, and metadata are stored in SQLite (configurable to other databases)
3. **Cost Tracking**: Automatic token usage tracking and cost estimation
4. **LangSmith Integration**: Full tracing support for debugging and monitoring
5. **Research Continuation**: Ability to continue existing research sessions with additional context
6. **RESTful API**: Clean REST endpoints for all operations

## Non-Blocking Execution

All research operations run **asynchronously** to prevent API blocking:

1. **POST /api/research**: Returns immediately with `research_id` and status `pending`
2. Research executes in background via `BackgroundTasks`
3. Status updates: `pending` → `running` → `completed` (or `failed`)
4. Client polls `GET /api/research/{research_id}` to check status and retrieve results

**Why non-blocking?**
- Research can take minutes to complete
- API remains responsive for other requests
- Multiple research sessions can run concurrently
- Client doesn't need to maintain long-lived connections

**Implementation**: FastAPI `BackgroundTasks` are added in `api/research.py`, executed by `services/research_service.py`.

## Setup

### Prerequisites

- Python 3.8+
- OpenAI API key
- Tavily API key (for web search)
- LangSmith API key (optional, for tracing)

### Installation

1. Clone the repository:
```bash
cd "ai research backend"
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
   - Copy `.env` file and fill in your API keys:
   ```bash
   # Edit .env file with your actual API keys
   OPENAI_API_KEY=sk-...
   TAVILY_API_KEY=tvly-...
   LANGSMITH_API_KEY=lsv2_...  # Optional
   ```

5. Initialize the database:
   - The database will be automatically created on first run
   - SQLite database file: `research.db`

## Running the Application Locally

### Step-by-Step Setup

1. **Navigate to project directory**:
   ```bash
   cd "ai research backend"
   ```

2. **Create virtual environment** (if not already created):
   ```bash
   python -m venv venv
   ```

3. **Activate virtual environment**:
   ```bash
   # Windows (PowerShell)
   venv\Scripts\Activate.ps1
   
   # Windows (CMD)
   venv\Scripts\activate.bat
   
   # Linux/Mac
   source venv/bin/activate
   ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Create `.env` file** (if not exists):
   ```bash
   # Create .env file in project root
   OPENAI_API_KEY=sk-your-openai-key-here
   TAVILY_API_KEY=tvly-your-tavily-key-here
   LANGSMITH_API_KEY=lsv2-your-langsmith-key-here  # Optional
   LLM_MODEL=gpt-4  # Optional, defaults to gpt-4
   DATABASE_URL=sqlite:///./research.db  # Optional, defaults to SQLite
   ```

6. **Start the FastAPI server**:
   ```bash
   uvicorn app.main:app --reload
   ```

   The `--reload` flag enables auto-reload on code changes (development only).

### Verify Installation

1. **Check API is running**:
   - Open browser: http://localhost:8000/docs
   - You should see Swagger UI with API documentation

2. **Test health endpoint** (optional):
   ```bash
   curl http://localhost:8000/health
   ```

### API Access Points

- **API Base**: http://localhost:8000
- **Interactive Docs (Swagger)**: http://localhost:8000/docs
- **Alternative Docs (ReDoc)**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

### Running in Production

For production, use a production ASGI server:

```bash
# Using gunicorn with uvicorn workers
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker

# Or using uvicorn directly (not recommended for production)
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**Note**: Update CORS settings in `main.py` to restrict origins in production.

## API Endpoints

### POST /api/research

Create a new research session and start research in the background.

**Request Body:**
```json
{
  "query": "What are the latest developments in quantum computing?",
  "continue_from": null  // Optional: research_id to continue from
}
```

**Response (202 Accepted):**
```json
{
  "research_id": "uuid-string",
  "status": "pending",
  "message": "Research started. Use GET /api/research/{research_id} to check status."
}
```

### GET /api/research/{research_id}

Get research results and status.

**Response (200 OK):**
```json
{
  "research_id": "uuid-string",
  "status": "completed",
  "query": "What are the latest developments in quantum computing?",
  "report": "Full research report...",
  "summary": "Research summary...",
  "reasoning": "Research reasoning...",
  "sources": [
    {"title": "...", "url": "..."},
    ...
  ],
  "token_usage": {
    "total_tokens": 5000,
    "prompt_tokens": 2000,
    "completion_tokens": 3000
  },
  "cost": 0.15,
  "trace_id": "langsmith-trace-id",
  "created_at": "2024-01-01T00:00:00",
  "updated_at": "2024-01-01T00:05:00"
}
```

**Status Values:**
- `pending`: Research session created, not yet started
- `running`: Research is currently in progress
- `completed`: Research completed successfully
- `failed`: Research failed with an error

### POST /api/research/{research_id}/continue

Continue an existing research session with additional context.

**Request Body:**
```json
{
  "additional_query": "Focus specifically on quantum error correction",
  "refine": false
}
```

**Response (202 Accepted):**
```json
{
  "research_id": "uuid-string",
  "status": "pending",
  "message": "Research continuation started. Use GET /api/research/{research_id} to check status."
}
```

## Research Continuation Logic

Research continuation allows you to build upon previous research with additional context or refined queries.

### How Continuation Works

1. **Original Research**: First research session completes and stores results in database
2. **Continuation Request**: Client calls `POST /api/research/{research_id}/continue` with:
   - `additional_query`: New query to add context
   - `refine`: Optional flag for refinement (future use)
3. **Query Combination**: `services/research_service.py` combines:
   - Original query from existing session
   - Additional query from request
   - Format: `"{original_query}\n\nAdditional context: {additional_query}"`
4. **New Research Execution**: Combined query runs through `open_deep_research` workflow
5. **Result Update**: New results overwrite previous results in the same session

### Implementation Details

- **Status Validation**: Continuation only allowed if status is not `running`
- **Non-Blocking**: Continuation runs in background (same as initial research)
- **Session Reuse**: Same `research_id` is used, results are updated
- **Cost Tracking**: New token usage is tracked and added to existing costs
- **Trace Tracking**: New trace ID stored (if LangSmith enabled)

### Use Cases

- **Deep Dive**: Start broad, then narrow focus with continuation
- **Refinement**: Add clarifying questions to improve research quality
- **Iterative Research**: Build comprehensive research through multiple continuations

## Database Models

### ResearchSession
- Main research session with status and metadata
- Links to summary, reasoning, and cost records

### ResearchSummary
- Stores research report, summary, and sources
- One-to-one relationship with ResearchSession

### ResearchReasoning
- Stores research reasoning and intermediate steps
- One-to-one relationship with ResearchSession

### ResearchCost
- Tracks token usage and estimated costs
- One-to-one relationship with ResearchSession

## Cost Tracking

The system automatically tracks token usage and calculates estimated costs for each research session.

### How It Works

1. **Token Extraction**: `services/research_service.py` extracts token usage from `open_deep_research` workflow results
2. **Cost Calculation**: `utils/cost.py` calculates cost based on model pricing:
   - Supports multiple models: GPT-4, GPT-4 Turbo, GPT-3.5, Claude 3 (Opus/Sonnet/Haiku)
   - Uses per-1K-token pricing for prompt and completion tokens
   - Falls back to conservative default if model unknown
3. **Persistence**: Token usage and cost stored in `ResearchCost` model:
   - `total_tokens`: Sum of prompt + completion tokens
   - `prompt_tokens`: Input tokens
   - `completion_tokens`: Output tokens
   - `estimated_cost`: Calculated USD cost

### Cost Model Pricing (as of 2024)

- **GPT-4**: $0.03/1K prompt, $0.06/1K completion
- **GPT-4 Turbo**: $0.01/1K prompt, $0.03/1K completion
- **GPT-3.5 Turbo**: $0.0015/1K prompt, $0.002/1K completion
- **Claude 3 Opus**: $0.015/1K prompt, $0.075/1K completion
- **Claude 3 Sonnet**: $0.003/1K prompt, $0.015/1K completion
- **Claude 3 Haiku**: $0.00025/1K prompt, $0.00125/1K completion

**Note**: Pricing is approximate and may vary. Actual costs depend on your provider and usage tier.

## LangSmith Tracing

LangSmith provides observability for all LangChain operations, enabling debugging and monitoring of research workflows.

### Setup

1. **Environment Variables** (in `.env`):
   ```bash
   LANGSMITH_API_KEY=lsv2_...          # Required for tracing
   LANGSMITH_PROJECT=deep-research     # Optional: project name
   LANGSMITH_ENDPOINT=https://api.smith.langchain.com  # Optional: custom endpoint
   ```

2. **Automatic Configuration**: `utils/tracing.py` sets up tracing on app startup:
   - Sets `LANGCHAIN_TRACING_V2=true`
   - Configures API key, project, and endpoint
   - If no API key, tracing is disabled (no errors)

### How It Works

1. **Trace ID Extraction**: `services/research_service.py` extracts trace ID from workflow results
2. **Storage**: Trace ID stored in `ResearchSession.langsmith_trace_id`
3. **Access**: Trace ID returned in `GET /api/research/{research_id}` response

### Viewing Traces

1. Go to [LangSmith Dashboard](https://smith.langchain.com)
2. Navigate to your project (default: `deep-research-backend`)
3. Find trace by trace_id from API response
4. View:
   - LLM calls (prompts, responses, token usage)
   - Tool invocations (search queries, results)
   - Workflow execution flow
   - Timing and performance metrics

**Benefits**:
- Debug failed research sessions
- Optimize prompts and workflows
- Monitor token usage and costs
- Track research quality over time

## Development

### Project Structure Principles

1. **API Layer** (`app/api/`): Handles HTTP requests/responses, validation
2. **Service Layer** (`app/services/`): Business logic, wraps open_deep_research
3. **Models** (`app/models/`): Database models (SQLAlchemy)
4. **Schemas** (`app/schemas/`): Request/response validation (Pydantic)
5. **Utils** (`app/utils/`): Reusable utilities (cost, tracing)

### Key Design Decisions

- **No Core Logic Modification**: The service layer only wraps `open_deep_research`, never modifies it
- **Background Execution**: All research runs asynchronously to prevent API blocking
- **Flexible Database**: SQLite for demo, easily switchable to PostgreSQL/MySQL
- **Environment-Based Config**: All sensitive data via environment variables

## Troubleshooting

### Import Errors

If you encounter import errors for `open_deep_research`:
- Ensure `langchain-experimental` is installed: `pip install langchain-experimental`
- Check that the package version is compatible

### Database Issues

- Delete `research.db` to reset the database
- Check `DATABASE_URL` in `.env` for correct database path

### API Key Issues

- Verify all API keys in `.env` are correct
- Check that environment variables are loaded (use `python-dotenv`)

## License

This is an intern assignment project.

## Notes

- This backend does NOT implement the deep research logic itself
- It wraps the existing `open_deep_research` workflow from LangChain
- All AI/ML logic comes from the LangChain library
- Focus is on infrastructure: APIs, persistence, monitoring, and cost tracking

