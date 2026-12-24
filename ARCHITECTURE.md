# Architecture — AI381 Diabetes ML Service

## Diagram
data/diabetes.csv -> src/train.py -> MLflow -> src/promote.py (gate >= 0.005)
-> src/export.py -> models/diabetes_champion_portable.pkl
-> Git push to main -> GitHub Actions CI (tests, security scan, push image to GHCR)
-> GitOps commit updates k8s/deployment.yaml -> Argo CD syncs k8s/ -> minikube (FastAPI :8000)

## Main Components
- **ML & Promotion Gate (`src/`):** Trains models, logs runs to MLflow, enforces promotion gate, and exports the champion model.
- **FastAPI API (`src/api.py`):** Exposes `/health`, `/predict`, and `/chat` on port `8000`. The `/chat` endpoint connects user messages to the LLM agent.
- **CI/CD & GitOps (`.github/workflows/`, `Dockerfile`, `k8s/`):** Runs tests/security scan, builds/pushes the container image, updates Git manifests, and deploys to Kubernetes.
- **Kubernetes / minikube:** Runs `diabetes-api` Pod and Service with probes, resource limits, and self-healing.

## LLM Agent & Observability

- **LLM Agent (`src/agent.py`):** Provides an AI assistant powered by Ollama. It accepts user messages, validates inputs, and uses tool calling to invoke the existing diabetes prediction functionality when all required patient measurements are provided.
- **Diabetes Prediction Tool:** The agent calls the existing prediction function from `src/api.py` through `diabetes_prediction_tool`. The ML model remains the source of prediction results; the LLM does not generate prediction values itself.
- **Guardrails:** Input validation enforces a maximum message length of 2000 characters, rejects detected prompt-injection patterns, and blocks detected email addresses and phone numbers. Raw prompts and patient measurements are not added to tracing attributes.
- **OpenTelemetry Tracing (`src/tracing.py`):** Instruments agent requests, Ollama LLM requests, and diabetes prediction tool calls. Spans include service and model metadata, operation status, and token usage when available.
- **Trace Export:** Console export is enabled by default. OTLP/HTTP export can be enabled by configuring `OTEL_EXPORTER_OTLP_ENDPOINT`. Actual delivery requires a reachable OpenTelemetry Collector.
- **Chat API (`src/api.py`):** Exposes the assistant through `POST /chat`, with input validation and appropriate HTTP error responses.

## Visual Architecture Diagram

```mermaid
flowchart TD
    User["User"] --> API["FastAPI Service"]

    API --> Predict["/predict"]
    API --> Chat["/chat"]

    Predict --> Model["Diabetes ML Model"]

    Chat --> Agent["LLM Agent"]
    Agent --> Guardrails["Input Validation & Guardrails"]
    Guardrails --> Ollama["Ollama LLM"]

    Ollama -->|"Tool call"| Tool["Diabetes Prediction Tool"]
    Tool --> Model
    Model -->|"Prediction result"| Agent
    Ollama -->|"Final response"| Agent
    Agent --> Chat

    Agent -.-> Tracing["OpenTelemetry Tracing"]
    Ollama -.-> Tracing
    Tool -.-> Tracing

    Tracing --> Console["Console Exporter"]
    Tracing -.->|"Optional OTLP/HTTP"| Collector["OpenTelemetry Collector"]

    API --> Metrics["Prometheus Metrics"]
```
