# 🚀 OnboardOps

### A thoughtful start for every new joiner.

Create an onboarding request, generate a task plan, and keep a human in charge of approval—even across application restarts.

**React · TypeScript · FastAPI · LangGraph · MCP · PostgreSQL · Docker**

## 🧰 Technology stack

| Layer | Technologies | Purpose |
|---|---|---|
| Frontend | React, TypeScript, Vite, CSS | Request creation, saved-plan tables, approvals, and reopening by ID |
| Backend | Python, FastAPI, Pydantic, Uvicorn | APIs, validation, and HTTP server |
| Workflows | LangGraph | Planning, approval interrupts, and resumption |
| Integrations | MCP Python SDK | Employee lookup server and client |
| Storage | PostgreSQL, Psycopg, PostgresSaver | Requests, plans, and durable workflow checkpoints |
| Vector search foundation | pgvector | Extension installed; embeddings and retrieval planned |
| Containers | Docker, Docker Compose | Backend services and isolated test environments |
| Quality checks | pytest, HTTPX, ESLint, TypeScript | API and integration tests, linting, and type checking |
| Version control | Git, GitHub | Change history and repository hosting |

## ✨ What works today

- **Pick up where you left off.** Create requests in React and reopen saved details by request ID.
- **Plan, prepared.** Generate and view HR, IT, and manager tasks, with duplicate-plan prevention.
- **Human, in control.** Approve or reject plans in the UI, with durable workflow pauses and safe decision retries.
- **Tools, connected.** MCP employee lookup feeds a LangGraph planning preview.
- **Behaviour, tested.** Unit tests and isolated PostgreSQL integration tests cover validation, concurrency, and recovery.

## 🏗️ Application architecture

```mermaid
flowchart TD
    Browser["Browser · React + TypeScript"]
    Vite["Local Vite server · localhost:5173"]
    Browser -->|"/api requests"| Vite

    subgraph Docker["Docker Compose network"]
        subgraph API["api container · FastAPI · port 8000"]
            Routes["API routes + Pydantic validation"]
            Planning["LangGraph · rule-based planning"]
            Review["LangGraph · approval interrupt / resume"]
            Preview["LangGraph · employee preview + MCP client"]
            Routes --> Planning
            Routes --> Review
            Routes --> Preview
        end
        MCP["mcp-tools container · port 8001 · /mcp<br/>Fictional employee directory"]
        DB[("db container · PostgreSQL + pgvector<br/>Requests · Plans · Workflow checkpoints")]
        Volume[("postgres_data · persistent volume")]
        Routes -->|"Psycopg · requests and plans"| DB
        Review -->|"PostgresSaver · checkpoints"| DB
        Preview -->|"MCP · Streamable HTTP"| MCP
        DB --- Volume
    end

    Vite -->|"Proxy /api to localhost:8000; strip /api"| Routes
```

- **Frontend:** runs outside Docker during development; Vite forwards API calls to FastAPI.
- **Planning:** deterministic LangGraph rules draft tasks; the API stores one plan per request.
- **Approval:** LangGraph pauses for a human decision and stores checkpoints in PostgreSQL. API retries reconcile workflow and saved-plan status after interrupted updates.
- **MCP:** the separate employee-preview endpoint looks up fictional directory records. Previews are not saved automatically or exposed in the UI yet.
- **Persistence:** requests, plans, and checkpoints survive container recreation through the database volume. pgvector is enabled; embeddings and policy search are planned.

Approval records a decision; it does not execute onboarding tasks. Request status and plan approval status are separate.

## 🏁 Get running

You’ll need Git, a Vite-compatible Node.js installation, and Docker Desktop running Linux containers. Commands below use PowerShell.

```powershell
git clone https://github.com/gautamikh/OnBoardOps.git
cd OnBoardOps
Copy-Item .env.example .env
```

Set a local database password in `.env`; keep it out of Git. Then start the backend:

```powershell
docker compose build api
docker compose up -d
docker compose ps
```

Wait for `db` to become healthy. Initialize the tables and workflow storage:

```powershell
docker compose cp database/001_onboarding_requests.sql db:/tmp/001_onboarding_requests.sql
docker compose exec db psql -U onboardops -d onboardops -v ON_ERROR_STOP=1 -f /tmp/001_onboarding_requests.sql
docker compose cp database/002_onboarding_plans.sql db:/tmp/002_onboarding_plans.sql
docker compose exec db psql -U onboardops -d onboardops -v ON_ERROR_STOP=1 -f /tmp/002_onboarding_plans.sql
docker compose exec api python -m app.checkpoints
```

These commands use the example database and username, `onboardops`. pgvector is enabled on first database initialization.

Start the frontend in another terminal, from the project root:

```powershell
cd frontend
npm ci
npm run dev
```

**[Open the app](http://localhost:5173) · [Explore the API](http://localhost:8000/docs) · [Check readiness](http://localhost:8000/ready)**

## 🎬 Try the flow

1. Create a request with fictional employee details and keep its **request ID**.
2. Click **Generate plan** to see the task table and **plan ID**.
3. Click **Start review**, then **Approve** or **Reject**.
4. Click **Refresh saved plan** to confirm the decision persists.
5. Refresh the browser, enter the request ID under **Open saved request**, and click **Open request**.
6. Click **Generate plan** again: an existing plan returns with the same ID and saved decision.

For an MCP-powered preview, use `/docs` to call `POST /plans/from-employee` with employee ID `EMP-001`, a job title, and a start date.

## 🧪 Check your changes

From the project root, run the full backend suite against a disposable test database:

```powershell
docker compose build api
docker build -f backend/Dockerfile.test -t onboardops-tests:dev ./backend
docker compose -p onboardops-integration -f compose.test.yaml up --abort-on-container-exit --exit-code-from tests
docker compose -p onboardops-integration -f compose.test.yaml logs tests
docker compose -p onboardops-integration -f compose.test.yaml down
```

Check the live MCP connection separately:

```powershell
docker compose exec api python -m app.mcp_check
```

From `frontend`, run `npm run build` and `npm run lint`. Tests simulate MCP lookup where needed; the live check verifies the actual server connection.

## 🔭 Up next

Authenticated reviewers · policy retrieval with pgvector · LLM-generated plans · approved task execution through MCP · production frontend deployment.

**Status:** Local portfolio prototype using fictional data and deterministic planning rules. Authentication, vector retrieval, and LLM calls are not implemented yet. No AI API key is currently required.

To stop the backend, run `docker compose down`. Avoid `-v` unless you intend to delete its database volume.
