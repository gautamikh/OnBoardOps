# 🚀 OnboardOps

### A thoughtful start for every new joiner.

**Retrieve policies. Draft a plan. Get approval. Create demo tickets.**

A local onboarding coordinator combining **React · TypeScript · FastAPI · LangGraph · MCP · Ollama · PostgreSQL/pgvector · Docker**.

## ✨ What you can do

- Create requests, browse recent requests, and reopen saved work.
- Look up fictional employees through an MCP directory.
- Choose an instant rules-based plan or a local AI plan grounded in retrieved policy passages.
- Inspect policy evidence, approve or reject, and recover decisions after restarts.
- Execute approved plans through MCP to create persistent local demo tickets. Retries reuse tickets.

## 🏗️ Architecture

```mermaid
flowchart TD
    User["Browser · React + TypeScript"] --> Web["web · Nginx · localhost:8080"]
    Dev["Optional Vite dev server · localhost:5173"] -->|"/api proxy"| API
    subgraph Docker["Docker Compose"]
        Web -->|"/api proxy"| API["api · FastAPI · localhost:8000"]
        API --> Graph["LangGraph · validate, retrieve, draft"]
        Graph --> Ollama["ollama · local generation + embeddings"]
        Graph --> DB[("PostgreSQL + pgvector")]
        API --> Review["LangGraph · interrupt / resume approval"]
        Review -->|"durable checkpoints"| DB
        API -->|"MCP Streamable HTTP"| MCP["mcp-tools · directory + approved-plan execution"]
        MCP -->|"check approval + insert tickets atomically"| DB
        API -->|"requests, plans, citations"| DB
        Migration["migrate · schema + checkpoint setup"] --> DB
        DB --- Data[("postgres_data")]
        Ollama --- Models[("ollama_data")]
    end
```

AI flow: **validate → embed query → filtered vector search → structured generation → validate citations and tasks → save draft → human review → explicit execution**.

Owners and deadlines come from structured policy fields, not model guesses; AI drafts task wording and must cite every retrieved passage exactly once. Model calls run outside database transactions. A unique request-to-plan constraint prevents duplicate plans; ticket uniqueness and a transaction prevent duplicate or partial demo execution. The MCP server independently checks approval and reads the saved tasks itself.

## 🧰 Technology stack

| Layer | Technologies | Role |
|---|---|---|
| Interface | React, TypeScript, Vite, CSS | Forms, browsing, policy evidence, approval and ticket screens |
| API | Python, FastAPI, Pydantic, HTTPX | Validation, model calls, application endpoints |
| Workflow | LangGraph, PostgresSaver | Planning and durable human approval |
| Local AI | Ollama, Qwen2.5 3B | Structured task generation |
| Retrieval | nomic-embed-text v1.5, pgvector | 768-dimensional embeddings and cosine search |
| Tools | MCP Python SDK | Fictional employee lookup and demo ticket execution |
| Storage | PostgreSQL, Psycopg | Requests, plans, evidence, checkpoints, tickets |
| Runtime | Docker Compose, Nginx | Local services, persistent volumes, frontend proxy |
| Checks | pytest, HTTPX, TypeScript, ESLint, GitHub Actions | Unit/integration checks, live MCP tests, build/lint |

## 🏁 Start locally (Windows / PowerShell)

Install Docker Desktop with Linux containers. Model downloads require several GB of disk; CPU inference may take a few minutes. No API key is needed. Node.js is only needed for frontend development outside Docker.

```powershell
git clone https://github.com/gautamikh/OnBoardOps.git
cd OnBoardOps
Copy-Item .env.example .env
```

Set `POSTGRES_PASSWORD` in `.env`. **For an existing checkout, keep your current `.env` and database password.**

```powershell
.\scripts\setup.ps1
```

The script builds images, starts services, applies additive schemas, and downloads the default chat and embedding models. Existing requests and plans are preserved. If PowerShell blocks scripts, run these commands individually:

```powershell
docker compose build api web
docker compose up -d
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama pull nomic-embed-text:v1.5
```

**[Open app](http://localhost:8080) · [API docs](http://localhost:8000/docs) · [Database readiness](http://localhost:8000/ready)**

## 🎬 Five-minute demo (after models load)

1. Click **Index demo policies** once. Repeating is safe for the bundled passages.
2. Create a fictional request, or expand **Start from employee directory (MCP)** and use `EMP-001` or `EMP-002`.
3. For a new request, select **Local AI + policy evidence**, then **Generate plan**.
4. Review the tasks and expand **Retrieved policy evidence**. Citations show which passages each task references.
5. Click **Start review**, then **Approve** (or reject to block execution).
6. Click **Create demo tickets**, then repeat it: ticket IDs remain unchanged.
7. Return to the workspace, browse requests, and reopen your saved plan. **Refresh tickets** retrieves persisted results.

One saved plan is retained per request. Changing planning mode never replaces an existing plan; create a new request to compare modes. Request status and plan approval status are separate.

## 🧪 Validate changes

```powershell
.\scripts\test.ps1
```

Tests use an isolated PostgreSQL database and real MCP server. Model responses are mocked for repeatability; a successful test run is not a measurement of model quality. Coverage includes citation rejection, vector search filters, persistence, concurrent decisions/execution, transaction rollback, and retries.

Check the running directory connection:

```powershell
docker compose exec api python -m app.mcp_check
```

Opt-in real-model check (creates a fictional request and demo tickets):

```powershell
docker compose exec api python -m app.live_check
```

Optional frontend development:

```powershell
cd frontend
npm ci
npm run dev
```

Vite proxies to the Docker API. `npm run build` checks TypeScript and creates the production bundle; `npm run lint` checks code quality. Docker serves the built app through Nginx.

## 🔧 Useful commands

```powershell
docker compose ps
docker compose logs api mcp-tools ollama migrate
docker compose down
```

Keep volumes to preserve records and downloaded models. Do not use `down -v` unless you intend to delete them. If a model is missing, rerun its pull command. If the model rejects a plan or times out, no new plan is saved; retry or select rules mode. Never substitute a different embedding model without reindexing compatible 768-dimensional embeddings.

## 📌 Scope and limitations

This is a **local portfolio MVP**, not a production HR system. Policies and directory records are fictional. Tickets are local records, not Jira/Slack/HR actions. Authentication, reviewer identity/audit history, real integrations, editable plan versions, and production deployment are future work. Keep the exposed services on localhost.

Retrieval uses exact cosine search over a small bundled corpus, filtered by department and location; no approximate index is needed at this scale. Citation validation checks source IDs and task structure, not factual entailment. Human review remains essential.

Local model API references: [Ollama generation](https://docs.ollama.com/api/generate) and [embeddings](https://docs.ollama.com/api/embed).
