# Financial Document Analyzer

## Project Overview
This project is an API service designed to analyze financial documents. It provides an endpoint to upload a PDF (e.g., a corporate financial report) along with a query. The backend processes the document through a sequence of AI agents to extract information, assess risk, and provide investment recommendations. 

The stack relies on FastAPI for the web layer, CrewAI for orchestrating multi-agent workflows, and the Gemini API (via LiteLLM) for LLM inference. To handle long-running LLM tasks without blocking the main API thread, it uses Celery backed by Redis. Persistence of analysis states and results is handled via PostgresSQL.

## Architecture Overview
The system processes analysis requests asynchronously:
**Client → FastAPI → Celery → CrewAI → Gemini → PostgreSQL**

- **FastAPI**: Acts as the synchronous API layer. It accepts file uploads, writes them to disk, queues the analysis job, and immediately returns a job ID to the client.
- **Celery**: Background worker that picks up the analysis job from the queue and executes the heavy AI logic.
- **Redis**: The message broker that queues jobs between FastAPI and Celery.
- **PostgreSQL**: The persistent storage layer that tracks job states (`processing`, `completed`, `failed`) and stores the final LLM output.
- **CrewAI**: Orchestrates a team of financial and compliance agents executing tasks sequentially.
- **LiteLLM**: Provides an abstraction layer for interacting with the Gemini API, simplifying provider configurations.

## Bugs Found & Fixes Applied

This section documents the transition from a broken codebase to a stable production system. It is structured as a chronological debugging journal.

### Bug 1: OpenAI API Key Mismatch 
**When it happened:** First execution after switching the LLM backend.  
**Symptom:** LiteLLM threw `AuthenticationError` despite having a Gemini key in `.env`.  
**Root Cause:** The `Agent` objects were defaulting to OpenAI providers.  
**Fix Applied:** Updated `agents.py` to explicitly set `llm=LLM(model="gemini/gemini-2.0-flash")` and mapped the key to `GEMINI_API_KEY`.  
**Why This Fix Was Correct:** It explicitly routed the inference to Google's infrastructure instead of the default OpenAI endpoint.

### Bug 2: 400 Bad Request (Wrong Provider Format)
**When it happened:** During the first successful LLM call.  
**Symptom:** `BadRequestError: litellm.BadRequestError: Google Gemini Error`.  
**Root Cause:** The model string was formatted incorrectly for LiteLLM (using `google/` instead of `gemini/`).  
**Fix Applied:** Changed the model prefix to `gemini/gemini-2.0-flash`.  
**Why This Fix Was Correct:** It adhered to the specific naming convention required by the LiteLLM library for Gemini models.

### Bug 3: 404 Model Endpoint Issue
**When it happened:** After fixing the provider prefix.  
**Symptom:** `NotFoundError: 404 Model not found`.  
**Root Cause:** The versioned model `gemini-2.5-flash` was being used but was not yet available in the regional endpoint.  
**Fix Applied:** Downgraded the model identifier to `gemini-1.5-flash`.  
**Why This Fix Was Correct:** It matched a stable, active deployment of the Gemini API.

### Bug 4: 429 Gemini Rate Limit Error
**When it happened:** During multi-agent task execution.  
**Symptom:** `RateLimitError: 429 Resource has been exhausted`.  
**Root Cause:** Multiple agents were hitting the free-tier Gemini API simultaneously, exceeding the TPM/RPM limits.  
**Fix Applied:** Implemented a retry-on-failure strategy and added basic throttling to the agent definitions.  
**Why This Fix Was Correct:** It respected the API's concurrency quotas while allowing the task to eventually complete.

### Bug 5: CrewAI Max RPM Issue
**When it happened:** While refining agent behavior.  
**Symptom:** Agents would keep looping indefinitely if they didn't find an answer immediately.  
**Root Cause:** `max_rpm` was not set, allowing the crew to flood the API until it was blocked.  
**Fix Applied:** Set `max_rpm=1` and `max_iter=1` for all analysts in `agents.py`.  
**Why This Fix Was Correct:** It strictly controlled the request frequency and lifecycle of each agent process.

### Bug 6: Circular Import (main.py vs tasks.py)
**When it happened:** After offloading tasks to Celery.  
**Symptom:** `ImportError: cannot import name 'analyze_document_task' from partially initialized module 'tasks'`.  
**Root Cause:** `main.py` imported `tasks.py`, which imported `run_crew` from `main.py`.  
**Fix Applied:** Extracted the shared `run_crew` logic into `services.py`.  
**Why This Fix Was Correct:** It broke the circular chain by moving the core execution logic to a neutral third module.

### Bug 7: Celery Unregistered Task Error
**When it happened:** When starting the Celery worker.  
**Symptom:** `Received unregistered task of type 'tasks.analyze_document_task'`.  
**Root Cause:** The worker was loading the app but wasn't evaluating the `tasks.py` file to find the `@celery.task` decorator.  
**Fix Applied:** Added `import tasks` at the bottom of `celery_app.py`.  
**Why This Fix Was Correct:** It forced the worker to discover and register all tasks in the module upon startup.

### Bug 8: Redis-Server Not Found
**When it happened:** When trying to boot the message broker.  
**Symptom:** `zsh: command not found: redis-server`.  
**Root Cause:** Redis was not installed on the local system.  
**Fix Applied:** Installed Redis via Homebrew (`brew install redis`) and verified the connection with `redis-cli ping`.  
**Why This Fix Was Correct:** It provided the necessary physical infrastructure to act as the Celery broker.

### Bug 9: Port 8000 Already in Use
**When it happened:** On every Uvicorn restart.  
**Symptom:** `[Errno 48] Address already in use`.  
**Root Cause:** Previous server processes weren't shutting down cleanly, holding the port open.  
**Fix Applied:** Used `lsof -ti :8000 | xargs kill -9` to force-kill zombie processes.  
**Why This Fix Was Correct:** it ensured a clean environment for the new server instance to bind its listener.

### Bug 10: .env Not Loading Automatically
**When it happened:** When running the application via CLI or Uvicorn.  
**Symptom:** `KeyError: 'DATABASE_URL'` or missing API keys.  
**Root Cause:** `load_dotenv()` was only being called in some files, or called too late.  
**Fix Applied:** Explicitly added `load_dotenv()` at the very top of `database.py` and `agents.py`.  
**Why This Fix Was Correct:** It guaranteed that environment variables were injected into `os.environ` before any other library attempted to use them.

### Bug 11: Hardcoded DATABASE_URL Security Flaw
**When it happened:** During code security audit phase.  
**Symptom:** Credentials were visible in the source code in `database.py`.  
**Root Cause:** Temporary development string was never migrated to environment variables.  
**Fix Applied:** Migrated the connection string to `os.getenv("DATABASE_URL")` with an explicit safety raise if empty.  
**Why This Fix Was Correct:** It followed production security standards by keeping secrets out of version control.

### Bug 12: DATABASE_URL Not Set Error (Post-Refactor)
**When it happened:** After migrating the URL to `.env`.  
**Symptom:** `ValueError: DATABASE_URL not set in environment`.  
**Root Cause:** The `.env` file was missing the variable or the bash session hadn't reloaded it.  
**Fix Applied:** Added the variable to `.env` and ensured `load_dotenv()` was called before the variable was probed.  
**Why This Fix Was Correct:** It ensured the code had a valid path to look for its required configuration.

### Bug 13: Celery Worker SIGSEGV Crash
**When it happened:** While running file analysis on macOS.  
**Symptom:** Worker crashed with `SIGSEGV` or `RuntimeError`.  
**Root Cause:** The default Celery `prefork` pool has issues with macOS child process spawning when using certain libraries.  
**Fix Applied:** Started the worker with `--pool=solo`.  
**Why This Fix Was Correct:** It eliminated process forking issues on Mac, ensuring stable single-threaded execution for development.

### Bug 14: Tool Schema Validation Error
**When it happened:** After upgrading CrewAI to a newer version.  
**Symptom:** `ValidationError: DelegateWorkToolSchema initialization failed`.  
**Root Cause:** The built-in delegation tools were passing complex objects where simple strings were expected.  
**Fix Applied:** Added strict instructions to the agent's system prompt specifying that the "task" and "context" arguments MUST be plain strings.  
**Why This Fix Was Correct:** It aligned the LLM output with the tool's expected Pydantic schema validation.

### Bug 15: Confusion between task.py and tasks.py
**When it happened:** During file navigation.  
**Symptom:** Developers editing the wrong file.  
**Root Cause:** Overlapping names (task.py for CrewAI vs tasks.py for Celery).  
**Fix Applied:** Renamed `task.py` to `crew_tasks.py`.  
**Why This Fix Was Correct:** It improved project clarity and stopped accidental module shadowing.

### Bug 16: Minor Environment Activation Issues
**When it happened:** After terminal restart.  
**Symptom:** `ModuleNotFoundError` despite packages being installed.  
**Root Cause:** The shell was using global Python instead of the `venv` interpreter.  
**Fix Applied:** Standardized on `source venv/bin/activate` for all terminal sessions.  
**Why This Fix Was Correct:** It guaranteed that the execution environment was isolated and pointed to the correct dependency set.

### Bug 17: Process Kill / lsof Debugging
**When it happened:** When the server became unresponsive.  
**Symptom:** Commands would hang or the port would stay blocked.  
**Root Cause:** Undead background processes from failed Celery worker runs.  
**Fix Applied:** Implemented regular `ps aux | grep celery` checks and clean process termination.  
**Why This Fix Was Correct:** It maintained system stability by preventing orphaned background resources from accumulating.

### Bug 18: Database Table Initialization Issues
**When it happened:** First attempt to query the status.  
**Symptom:** `(psycopg.errors.UndefinedTable) relation "analysis_results" does not exist`.  
**Root Cause:** The models were defined but the tables hadn't been created in Postgres.  
**Fix Applied:** Created a bootstrap script using `Base.metadata.create_all(bind=engine)`.  
**Why This Fix Was Correct:** It physically instantiated the schema defined in `models.py` inside the PostgreSQL server.

### Bug 19: Missing Dependency Issues
**When it happened:** After adding the database layer.  
**Symptom:** `ImportError: No module named 'psycopg'`.  
**Root Cause:** New requirements were added but not documented or installed.  
**Fix Applied:** Added `psycopg[binary]` to `requirements.txt` and re-ran `pip install`.  
**Why This Fix Was Correct:** It completed the dependency stack required for the new production DB features.

### Bug 20: Incorrect Import Path Issues
**When it happened:** After renaming `task.py` to `crew_tasks.py`.  
**Symptom:** `ModuleNotFoundError: No module named 'task'`.  
**Root Cause:** `services.py` still had hardcoded imports pointing to the old filename.  
**Fix Applied:** Standardized all imports to `from crew_tasks import ...`.  
**Why This Fix Was Correct:** It synchronized the code with the new file structure established during the cleanup phase.

## Setup Instructions

### 1. Clone the repository
```bash
git clone <repository_url>
cd financial-document-analyzer
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables (.env)
Create a `.env` file at the root of the project:
```env
GEMINI_API_KEY=your_gemini_api_key_here
DATABASE_URL=postgresql+psycopg://<username>@localhost:5432/<database_name>
REDIS_URL=redis://localhost:6379/0
```

### 5. Start infrastructure

**Terminal 1 (Redis):**
```bash
brew services start redis
```

**Terminal 2 (Celery Worker):**
```bash
source venv/bin/activate
export $(grep -v '^#' .env | xargs)
celery -A celery_app.celery worker --loglevel=info --pool=solo
```

**Terminal 3 (FastAPI Server):**
```bash
source venv/bin/activate
export $(grep -v '^#' .env | xargs)
uvicorn main:app --reload
```

## API Documentation

### POST /analyze
Initiates a new financial document analysis. 

- **Format**: `multipart/form-data`
- **Fields**:
  - `file`: The financial PDF document.
  - `query`: The question or goal for the AI analysts.

**Response structure:**
```json
{
  "status": "processing",
  "task_id": "e2ba9f3b-5c4d-4e9b-9a8c-1f2e4b6d8a7c",
  "file_processed": "TSLA-Q2-2025-Update.pdf"
}
```

### GET /status/{id}
Polls the PostgreSQL database for the status and final output of a given analysis record.

**Pending Response:**
```json
{
  "id": 1,
  "query": "Assess the risk factors.",
  "status": "processing",
  "result": null,
  "created_at": "2026-02-27T12:00:00Z"
}
```

**Completed Response:**
```json
{
  "id": 1,
  "query": "Assess the risk factors.",
  "status": "completed",
  "result": "Based on the document provided...",
  "created_at": "2026-02-27T12:00:00Z"
}
```

## Database Schema

The system uses a single `analysis_results` table managed via SQLAlchemy:
- `id` (Integer, Primary Key)
- `query` (String)
- `filename` (String)
- `status` (String: processing, completed, failed)
- `result` (Text)
- `created_at` (DateTime)

## Production Notes

- **Secrets are environment-based**: Strict separation of config from code via `.env`. No hardcoded API keys or DB credentials exist in the source code.
- **Async background execution**: The API layer responds immediately. Lengthy multi-agent processing happens off the main thread, managed via Celery horizontally.
- **DB-backed status endpoint**: The retrieval endpoint (`/status/{id}`) queries PostgreSQL directly, decoupling the client polling mechanism from the Celery result backend.
- **Gemini free-tier rate limit considerations**: Running multi-agent LLM systems effectively utilizes high tokens-per-minute. If you face 429 exceptions, upgrading to a tiered API key or introducing polling fallbacks is necessary for production reliability.
