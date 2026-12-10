# DevPilot AI

DevPilot AI is a developer workspace for project management and AI-assisted software workflows. The repository includes a React/Vite frontend and a FastAPI backend with Gemini chat and an initial sequential Planner-Coder-Reviewer workflow.

## Frontend

From the repository root:

```powershell
npm install
npm run dev
```

## Backend

The backend lives in `backend/`. Python 3.10 or newer is required.

From the repository root, install the backend dependencies and start the API:

```powershell
python -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
Set-Location backend
python -m uvicorn app.main:app --reload
```

The API listens at `http://127.0.0.1:8000` by default.

### API documentation

- Interactive Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI schema: `http://127.0.0.1:8000/openapi.json`
- Health check: `GET http://127.0.0.1:8000/api/health`
- Gemini chat: `POST http://127.0.0.1:8000/api/chat`
- Start a workflow: `POST http://127.0.0.1:8000/api/workflows`
- Read workflow results: `GET http://127.0.0.1:8000/api/workflows/{workflow_id}`
- Stream workflow events: `GET http://127.0.0.1:8000/api/workflows/{workflow_id}/events` (SSE)
- Approve or reject generated files: `POST http://127.0.0.1:8000/api/workflows/{workflow_id}/approval`

Chat requests contain a `messages` array with `role` (`system`, `user`, or `assistant`) and `content`. An optional `model` overrides the configured Gemini model for that request:

```json
{
  "messages": [
    { "role": "system", "content": "Be concise." },
    { "role": "user", "content": "Explain this function." }
  ],
  "model": "gemini-2.5-flash"
}
```

The response contains the generated `content` and the model used. Provider failures are returned as sanitized `502` responses; missing Gemini configuration returns `503`.

### Agent workflow

Create a workflow with a project ID and task:

```json
{
  "project_id": "your-project-id",
  "task": "Add a health status card to the dashboard",
  "model": "gemini-2.5-flash"
}
```

The API returns a workflow ID immediately. Subscribe to its `events` endpoint for persisted Server-Sent Events, or poll the workflow endpoint for agent statuses and structured results. The sequence is Planner → Coder → Reviewer. Each agent has at most two total attempts for provider or structured-output failures. Reviewer-requested changes stop the workflow without writing files.

When the reviewer approves the proposal, the workflow enters `awaiting_approval`. Inspect the proposed file contents in the workflow result, then explicitly approve or reject:

```json
{ "approved": true }
```

Approved files are created under `<DEVPILOT_WORKSPACE_ROOT>/<project_id>/`. Paths are validated to stay inside that project directory, and existing files are never overwritten. Rejected proposals are not written. Debugger and Testing agents are not included yet.

### Configuration

Backend settings are read from environment variables with the `DEVPILOT_` prefix. Copy `backend/.env.example` to `backend/.env` to configure local development:

| Variable | Default | Description |
|---|---|---|
| `DEVPILOT_DATABASE_URL` | `sqlite:///./devpilot.db` | SQLAlchemy database URL. |
| `DEVPILOT_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed browser origins. |
| `DEVPILOT_GEMINI_API_KEY` | unset | Gemini API key. Keep it in the backend environment; it is never returned to the frontend. |
| `DEVPILOT_GEMINI_MODEL` | `gemini-2.5-flash` | Default model used when a request does not select one. |
| `DEVPILOT_WORKSPACE_ROOT` | `./workspace` | Root directory for generated files after human approval. |

The SQLAlchemy models define projects, conversations, workflow runs, per-agent execution results, and replayable workflow events. Tables are created at application startup for this initial development setup; use migrations before evolving or deploying the schema.

Run backend tests from the `backend/` directory:

```powershell
python -m unittest discover -s tests -v
```
