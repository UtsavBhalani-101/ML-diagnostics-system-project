# ML Diagnostic Engine

A diagnostic-first machine learning system that evaluates dataset integrity and structural validity before permitting model execution.

Modeling is not the default action.
It is a consequence of validated data.

---

## Why This Exists

Most ML workflows prioritize speed of model training over data validity.

This system reverses that order.

Instead of:

```
Upload → Train → Inspect Accuracy
```

It enforces:

```
Upload → Diagnose → Synthesize Verdict → (Maybe) Model
```

Model execution is granted only after centralized diagnostic evaluation.

---

## Core Principles

- Diagnostics before modeling
- Centralized decision authority
- Explicit forward-only state transitions
- Single dataset per session
- No silent overrides
- Permission derived from severity hierarchy

---

## High-Level Workflow

1. Create a diagnostic session
2. Upload and validate dataset
3. Inspect dataset schema and set target column
4. Run structural diagnostics (Layer 1)
5. Run feature-level diagnostics (Layer 2)
6. Generate actionable recommendations (Layer 3)
7. Synthesize final decision/verdict (Layer 4)
8. If permitted → run baseline conditional modeling (Layer 5)

All modeling permissions are determined centrally by the synthesized Layer 4 decision.

---

## Architecture Overview

The system is composed of four primary layers:

### 1. Backend API (FastAPI)

The REST interface orchestrating the workflow with session scoping.

**Responsibilities:**

- Session management (create, retrieve, reset)
- File upload and validation
- Dataset schema inspection
- Target column validation
- Sequential execution of Layers 1 through 5
- Result retrieval per layer

**Key endpoints include:**

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/sessions/new` | Create a new session |
| `POST` | `/validate-file` | Upload and validate dataset |
| `POST` | `/set-target-column` | Set and validate target |
| `POST` | `/run-analysis` | Execute Layer 1 (Structural) |
| `POST` | `/diagnostics/layer2` | Execute Layer 2 (Feature-level) |
| `POST` | `/diagnostics/layer3` | Generate Layer 3 (Recommendations) |
| `POST` | `/diagnostics/layer4` | Synthesize Layer 4 (Decision) |
| `POST` | `/diagnostics/models` | Execute Layer 5 (Modeling) |

### 2. Session Engine (State Controller)

The enforcement layer of the system.

**Responsibilities:**

- Forward-only state transitions
- Dataset lifecycle management
- Diagnostic report storage per session
- Verdict synthesis and session memory wipe

The session engine guarantees:

- No step skipping (Layer 1 -> Layer 2 -> Layer 3 -> Layer 4 -> Layer 5)
- No duplicate uploads without reset
- No modeling before diagnostics decision

### 3. Diagnostic Engine

Diagnostics are organized into 5 robust layers:

#### Layer 1 — Structural Triage
Dataset-level integrity analysis independent of target selection (missingness, degenerate features, structural anomalies).

#### Layer 2 — Feature-Level Diagnostics
In-depth diagnostic analysis per feature type (e.g., numeric pipeline with distinct phases for bounds, distributions, and outliers).

#### Layer 3 — Contextual Recommendations
Actionable steps prescribed to the user to fix dataset anomalies detected in Layers 1 and 2.

#### Layer 4 — Verdict Synthesis
Decision logic that synthesizes prior diagnostics into an execution permission slip (e.g., `PROCEED`, `WARNING`, `BLOCK`).

#### Layer 5 — Conditional Baseline Modeling
Runs baseline models only if the Layer 4 decision grants permission. It honors the verdict logic inherently.

### 4. Verdict Synthesis

Permission logic is centralized within Layer 4 and the Session Engine.

**Severity decisions:**

| Condition | Verdict | Effect |
|-----------|---------|--------|
| `BLOCK` | `BLOCKED` | Modeling disabled in Layer 5 |
| `WARNING` | `CONSTRAINED` | Modeling allowed with warnings/limits |
| `PROCEED` | `ALLOWED` | Full modeling access |

Diagnostics do not enforce constraints directly.
They only produce findings.
The Verdict determines permissions.

---

## System State Machine

The engine follows a strict forward-only progression per session:

```
NO_SESSION -> DATA_UPLOADED -> TARGET_SELECTED -> 
  LAYER1_DONE -> LAYER2_DONE -> LAYER3_DONE -> LAYER4_DONE -> 
  MODEL_READY -> MODEL_EXECUTED
```

The only backward transition:

```python
reset_session()
```

State enforces order.
Verdict enforces permissions.

---

## What Makes This Different

| Traditional ML Tools | ML Diagnostic Engine |
|----------------------|----------------------|
| Modeling is default | Modeling is earned |
| Warnings are advisory | Warnings affect permissions |
| Failures may be silent | Critical findings block execution |
| Constraints are scattered | Constraints derived centrally |
| Multiple datasets active | One dataset per session |
| Loose workflow order | Strict state enforcement |

This system prioritizes epistemic integrity over convenience.

---

## Project Structure

```
Backend/
  api.py
  diagnostic_session.py
  session_manager.py
  states.py
  file_support_check.py
  main.py

engine/
  Layer_1/
  Layer_2/
  Layer_3/
  Layer_4/
  Layer_5/
  main_engine.py

frontend/
  apps/
    web/         # Next.js Application
  packages/      # Shared configs and UI components

uploads/
results/
  layer_1/
  layer_2/
  layer_3/
  layer_4/
  layer_5/
tests/
```

Internal diagnostic heuristics are implemented within the engine modules, split into distinct modular layers.

---

## How to run

### Backend

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn Backend.api:app --reload --port 8100
```

API available at: `http://127.0.0.1:8100`

Docs available at: `http://127.0.0.1:8100/docs`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend available at: `http://localhost:3001`

---

## Example Usage (API)

```bash
# 1. Start a new session
curl -X POST http://127.0.0.1:8100/sessions/new

# (Assume session ID returned is 'SESSION_123')

# 2. Upload file
curl -X POST http://127.0.0.1:8100/validate-file \
  -F "session_id=SESSION_123" \
  -F "file=@data.csv"

# 3. Set target
curl -X POST http://127.0.0.1:8100/set-target-column \
  -H "Content-Type: application/json" \
  -d '{"session_id": "SESSION_123", "target_column": "income"}'

# 4. Run Layer 1 & 2 diagnostics
curl -X POST http://127.0.0.1:8100/run-analysis \
  -H "Content-Type: application/json" \
  -d '{"session_id": "SESSION_123"}'
curl -X POST http://127.0.0.1:8100/diagnostics/layer2 \
  -H "Content-Type: application/json" \
  -d '{"session_id": "SESSION_123"}'

# 5. Get Recommendations (Layer 3) & Decision (Layer 4)
curl -X POST http://127.0.0.1:8100/diagnostics/layer3 \
  -H "Content-Type: application/json" \
  -d '{"session_id": "SESSION_123"}'
curl -X POST http://127.0.0.1:8100/diagnostics/layer4 \
  -H "Content-Type: application/json" \
  -d '{"session_id": "SESSION_123"}'

# 6. Execute Baseline Model (Layer 5)
curl -X POST http://127.0.0.1:8100/diagnostics/models \
  -H "Content-Type: application/json" \
  -d '{"session_id": "SESSION_123"}'
```

---

## Design Philosophy

| Component | Role |
|-----------|------|
| Signals | Extract quantitative facts |
| Logic | Interpret facts |
| Diagnostics | Produce standardized findings from Layer 1 and 2 |
| Recommendations | Generate actionable remediation steps in Layer 3 |
| Decision/Verdict | Synthesize severity into permission in Layer 4 |
| Conditional Model | Auto-train baselines respecting Verdict in Layer 5 |
| Session Manager | Centralized state engine scoped uniquely per user flow |
| State Machine | Prevent workflow violations or step-skipping |

---

## Future Direction

- Persistent session storage (Redis/DB)
- User authentication
- Advanced feature-level bounds testing options
- Programmatic API extensions