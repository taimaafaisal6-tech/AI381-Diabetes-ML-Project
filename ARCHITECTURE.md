# Architecture — AI381 Diabetes ML Service

## 1. Overview

A diabetes prediction service made of a scikit-learn model, a FastAPI app and a self-hosted LLM agent (Ollama). It is deployed to minikube with GitOps and monitored with Prometheus and Grafana.

## 2. Training and Delivery Flow

Training and promotion are run manually. Delivery is automatic after a push to `main` (documentation-only changes are skipped).

```mermaid
flowchart LR
    Data["data/diabetes.csv"] --> Train["src/train.py"]
    Train --> MLflow["MLflow (local SQLite)"]
    MLflow --> Gate["src/promote.py (gain >= 0.005)"]
    Gate --> Export["src/export.py"]
    Export --> Pkl["models/*.pkl"]
    Pkl --> Git["Push to main"]
    Git --> Test["CI: lint, tests, manifest checks"]
    Test --> Smoke["CI: train, gate, export smoke test"]
    Smoke --> Image["Build, Trivy scan, container smoke test"]
    Image --> GHCR["Push image to GHCR"]
    GHCR --> GitOps["Commit new image tag to k8s/deployment.yaml"]
    GitOps --> Argo["Argo CD syncs k8s/"]
    Argo --> Cluster["minikube"]
```

## 3. Runtime Architecture

```mermaid
flowchart TD
    User["User"] --> Service["Service diabetes-api :8000"]
    Service --> API["FastAPI (2 replicas)"]

    API -->|"POST /predict"| Model["Champion ML model"]
    API -->|"POST /chat"| Guard["Input guardrails"]
    Guard --> Agent["LLM agent"]
    Agent <-->|"chat and tool calls"| Ollama["Ollama (qwen2.5:1.5b)"]
    Ollama --- PVC["PVC ollama-models 10Gi"]
    Agent -->|"diabetes_prediction tool"| Model

    Agent -.-> Traces["OpenTelemetry spans"]
    Traces -.->|"OTLP/HTTP"| Collector["OpenTelemetry Collector"]
    Collector -.-> Logs["Collector logs"]

    Prometheus["Prometheus"] -.->|"scrapes /metrics every 30s"| API
    Grafana["Grafana"] --> Prometheus
```

## 4. Main Components

| Component | Location | Responsibility |
|---|---|---|
| ML pipeline | `src/train.py`, `src/preprocessing.py` | Trains Logistic Regression, Random Forest and Gradient Boosting; logs runs to MLflow |
| Promotion gate | `src/promotion_gate.py`, `src/promote.py` | Promotes a candidate only if CV F1 improves by at least 0.005 |
| API | `src/api.py` | `/health`, `/predict`, `/chat`, `/metrics` |
| LLM agent | `src/agent.py` | Calls Ollama and runs the prediction tool |
| Tracing | `src/tracing.py` | OpenTelemetry spans for agent, LLM and tool calls |
| CI/CD | `.github/workflows/ci-cd.yml` | Test, scan, publish image, update the manifest |
| Deployment | `k8s/`, `argocd/application.yaml` | API, Ollama, OpenTelemetry Collector, Services, PVC, ServiceMonitor |
| Monitoring | `monitoring/` | Grafana dashboard and SLO alert rule |

## 5. LLM Agent

- The ML model is the only source of prediction values. The tool validates the eight measurements with the same schema as `/predict`.
- **Guardrails:** messages are limited to 2000 characters; known prompt-injection phrases, email addresses and phone numbers are rejected.
- **Tracing:** spans record the model name, operation, status and token usage. The application does not add prompts or measurements as span attributes. Recorded exceptions may contain error details.

### Why Ollama instead of vLLM

The project runs on a local minikube cluster without a GPU. Ollama runs small quantized models on CPU, downloads them with one command and supports tool calling. vLLM is mainly built for high-throughput GPU serving, which this academic workload does not need. The trade-off is lower throughput when many requests arrive together; vLLM should be reconsidered if GPU nodes and concurrent traffic are added. No Ollama versus vLLM benchmark was run.

## 6. Kubernetes Deployment

| Workload | Replicas | Requests | Limits |
|---|---|---|---|
| `diabetes-api` | 2 | 100m CPU, 256Mi | 500m CPU, 512Mi |
| `ollama` | 1 | 500m CPU, 1Gi | 4 CPU, 4Gi |
| `otel-collector` | 1 | 50m CPU, 64Mi | 200m CPU, 256Mi |

- The API uses rolling updates (`maxUnavailable: 0`), liveness and readiness probes on `/health`, and runs as a non-root user.
- Ollama downloads the model on first start and stores it on the PVC.
- Argo CD has `prune` and `selfHeal` enabled, so Git is the source of truth.
- The API and Ollama run in `default`, Argo CD in `argocd`, Prometheus and Grafana in `monitoring`.

## 7. Monitoring and Alerting

- **ServiceMonitor** `default/diabetes-api` scrapes `/metrics` every 30 seconds.
- **Grafana dashboard:** request rate, 5xx errors, P95 latency, predictions by label, CPU, memory, LLM tokens and prediction drift.
- **SLO alert** `DiabetesAPIHighErrorRate`: fires when more than 5% of requests return 5xx for 2 minutes.
- Prometheus and Grafana are installed with the `kube-prometheus-stack` Helm chart. The alert rule is applied manually and the dashboard is imported manually (see `RUNBOOK.md`).

## 8. Known Limitations

- MLflow uses local SQLite, and model promotion is manual.
- Guardrails are pattern-based and can be bypassed.
- The small LLM may call the tool incorrectly or misreport its result.
- `/chat` and `/predict` have no authentication or rate limiting.
- Ollama runs as a single replica.
- The Collector only writes traces to its log; they are not stored or searchable.
- The drift panel tracks predicted labels only, not changes in the input features.
