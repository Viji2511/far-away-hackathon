# AI-Assisted Software Development Handoff System

This document outlines the architecture, configuration, and execution guidelines for the AI-assisted software development handoff system (Phase 1 & Phase 2).

---

## 1. System Architecture

The handoff system captures code changes on pushes and pull requests, normalizes them, analyzes the changes via an LLM, and produces a structured, actionable handoff report.

```mermaid
graph TD
    A[Push / PR Event] -->|Triggers| B[GitHub Actions Runner]
    B -->|Checkout & Setup| C[Start FastAPI Backend in Background]
    B -->|Run CLI Collector| D[Extract Git & PR Context]
    D -->|Produce| E[HandoffContext JSON]
    D -->|POST HandoffContext| F[FastAPI Endpoint: /api/handoff/generate]
    F -->|Analyze Context| G[LLM Service & Provider]
    G -->|Truncate & Prioritize Diff| H[Prompt Assembly]
    H -->|Query REST API| I[LLM API Gemini/OpenAI]
    I -->|Enforced JSON Response| J[Pydantic Validation]
    J -->|Return Structured JSON| F
    F -->|Return Handoff Note JSON| D
    D -->|Save & Log| K[handoff.json]
    B -->|Upload Artifacts| L[GitHub Workflow Artifacts]
```

The system is highly modular and consists of:
1. **GitHub Actions Workflow** (`.github/workflows/handoff.yml`): Automates context extraction, mounts the FastAPI API endpoint in the background, calls the CLI parser, and archives artifacts.
2. **Context Collector** (`scripts/handoff/collector.py`): Parses event webhook metadata and queries GitHub's REST API (or falls back to local git commands) to pull file statuses and unified diffs.
3. **LLM Generation Service** (`scripts/handoff/llm_service.py`): Governs system prompts, context truncation logic, REST API calls, Pydantic schemas, and structured parsing.
4. **FastAPI Endpoint** (`interface/app.py`): Hosts the `POST /api/handoff/generate` route, allowing other systems (CLI, frontend, or automation) to generate handoffs.
5. **CLI Utility** (`scripts/handoff/cli.py`): Integrates the pipeline, orchestrating the collection and posting of context, saving outputs, and rendering logs.

---

## 2. CI/CD Workflow & Triggers

The GitHub Actions workflow triggers on:
- **`push` events** on all branches.
- **`pull_request` events** when they are `opened`, `reopened`, or `synchronize` (updated).

It filters out unrelated activities (starring, tagging, labeling) to minimize resource usage.

### Job Steps
1. **Repository Checkout**: Clones the repo.
2. **Python Setup**: Prepares Python 3.11 with pip caching.
3. **Install Dependencies**: Installs packages listed in `requirements.txt`.
4. **FastAPI Spin-up**: Starts FastAPI locally in the background using `nohup uvicorn` and polls until the server is ready.
5. **Run CLI Engine**: Executes the Python CLI, collecting git context and querying the FastAPI server.
6. **Artifact Archiving**: Uploads `handoff_context.json` and `handoff.json` as job artifacts.

---

## 3. Data Schemas

### `HandoffContext` Schema (Phase 1)
Contains raw metadata and the diff of the code changes:
```json
{
  "repository": "Viji2511/far-away-hackathon",
  "event_type": "pull_request",
  "commit": "newsha1234567890abcdef1234567890abcdef",
  "author": "pr-author",
  "branch": "feature-branch",
  "pr_number": 42,
  "pr_title": "Optimized fire response calculations",
  "pr_description": "This PR optimizes Dijkstra lookup and conforms travel times.",
  "base_branch": "main",
  "head_branch": "feature-branch",
  "changed_files": ["data/road_network.py", "interface/app.py"],
  "additions": [],
  "modifications": ["data/road_network.py", "interface/app.py"],
  "deletions": [],
  "diff": "...",
  "commit_message": "feat: optimized route calculations"
}
```

### `Handoff` Schema (Phase 2)
The structured AI evaluation output:
```json
{
  "handoff_required": true,
  "summary": "FastAPI caching was added, but the websocket integration remains pending.",
  "changes": [
    "Added lru_cache for routing in data/road_network.py"
  ],
  "completed_work": [
    "Dijkstra routing cache calibration"
  ],
  "unresolved_work": [
    "Wire cache updates to active socket loops"
  ],
  "potential_risks": [
    "Stale cache in fast-moving simulation rounds"
  ],
  "tests_required": [
    "Verify websocket packet speed metrics"
  ],
  "next_steps": [
    "Mount road cache triggers in interface/app.py step loops"
  ],
  "recommended_owner": "backend-lead",
  "priority": "MEDIUM"
}
```

---

## 4. API Endpoints

### `POST /api/handoff/generate`
- **Request Body**: `HandoffContextSchema` (JSON matching the Phase 1 schema)
- **Response Body**: `HandoffResponseSchema` (JSON matching the Phase 2 schema)
- **Error Statuses**:
  - `422 Unprocessable Entity`: Provided JSON context is missing required fields or has invalid types.
  - `500 Internal Server Error`: An unexpected runtime error occurred inside the handoff service.

---

## 5. LLM Configuration & Prompt Strategy

### Environment Variables
- `LLM_API_KEY`: API authentication key. Must be set in GitHub Secrets or local environments.
- `LLM_MODEL`: Model identifier (e.g. `gemini-1.5-flash` or `gpt-4o`). Defaults to local `mock` provider if unset.

### Model Routing
- If `LLM_MODEL` is unset or set to `"mock"`, the system routes requests to the offline `MockProvider`, which mimics LLM behaviors for testing.
- If `LLM_MODEL` contains `"gemini"`, it routes to the `GeminiProvider` using REST calls with a strict JSON schema.
- If `LLM_MODEL` contains `"gpt"` or `"o1"`, it routes to the `OpenAIProvider` using REST calls with strict JSON schemas.

### Context Truncation & Prioritization
To prevent token-limit failures on large diffs, `LLMService` applies a split-and-sort mechanism on the unified diff:
1. **Priority Sorting**: Files are categorized. Python source code, JS/TS source code, HTML, CSS, and configuration files are prioritized. Lockfiles (like `package-lock.json` or `poetry.lock`) are deprioritized.
2. **Context Window Cap**: The diff text is compiled file-by-file until it hits a 40,000 character budget.
3. **Exclusion Warning**: If any files are omitted due to budget constraints, their filenames are listed in a warning block at the end of the diff so the LLM is aware of the omissions.

### System Prompt Guiding Rules
The system prompt contains instruction sets enforcing standard developer handoff practices:
1. **Analyze Only Context**: Do not hallucinate facts or assume missing files.
2. **Evidence-Based Risks**: Do not label something broken unless logs or syntax errors show it.
3. **Distinguish Statuses**: Separate what is done from what is unresolved.
4. **No Credentials/Secrets**: Never log or output tokens or keys.
5. **Strict JSON**: Respond with JSON matching the schema, with no markdown wrappers or preambles.

---

## 6. Error Handling & Fallbacks

The system is designed with **CI/CD preservation** in mind: **The handoff generator will never cause a GitHub pipeline to fail due to LLM errors.**

### Handled Edge Cases
- **Missing API Keys**: If `LLM_API_KEY` is not set, the generator generates a fallback context indicating that configuration is missing and exits with code 0.
- **LLM Timeout or Outages**: If the API times out (default 30s) or returns 503, the service returns a default handoff note detailing the outage and exits 0.
- **Invalid LLM JSON**: If the response is corrupt or misses fields, Pydantic captures the validation failure and returns a safe fallback dictionary.

---

## 7. Local testing

### A. Run Unit & Integration Tests
Run all tests offline using Python's built-in discovery:
```bash
py -m unittest discover -s scripts/handoff/tests -p "test_*.py"
```

### B. Run Handoff locally
1. Launch the FastAPI server:
   ```bash
   uvicorn interface.app:app --host 127.0.0.1 --port 8000
   ```
2. In a separate terminal, trigger context collection and handoff analysis using local git history:
   ```bash
   py scripts/handoff/cli.py --api-url http://127.0.0.1:8000/api/handoff/generate
   ```
3. Inspect `handoff_context.json` and `handoff.json` in your project root!
