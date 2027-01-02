# AI381 Diabetes ML Project

An end-to-end Machine Learning and MLOps system for diabetes prediction using the **Pima Indians Diabetes Dataset**. The project demonstrates a complete machine learning workflow, including data preprocessing, model training, experiment tracking, model promotion, API-based inference, LLM evaluation, automated testing, containerization, CI/CD, and Kubernetes deployment.

## 1. Project Overview

The goal of this project is to develop a reproducible diabetes prediction service while applying MLOps practices throughout the machine learning lifecycle.

The system combines two main components:

- **Machine Learning Prediction Pipeline:** Trains, evaluates, tracks, and manages diabetes classification models.
- **LLM-Based Diabetes Assistant:** Evaluates language model responses using predefined test cases and a baseline-based quality gate.

The project also integrates API development, automated testing, Docker, GitHub Actions, Kubernetes, and GitOps practices.

## 2. Dataset & Problem Definition

- **Dataset:** Pima Indians Diabetes Dataset.
- **Task:** Binary classification.
- **Target Variable:** `Outcome`.
- **Input Features:** Eight clinical and demographic features:
  - `Pregnancies`
  - `Glucose`
  - `BloodPressure`
  - `SkinThickness`
  - `Insulin`
  - `BMI`
  - `DiabetesPedigreeFunction`
  - `Age`

### Data Preprocessing

Invalid zero values in selected clinical features (`Glucose`, `BloodPressure`, `SkinThickness`, `Insulin`, and `BMI`) are treated as missing values and handled within the preprocessing pipeline.

The preprocessing and training workflow is designed to support consistent model evaluation and reproducibility.

## 3. Machine Learning Pipeline

The machine learning pipeline is responsible for training and evaluating candidate models.

### Models Evaluated

The training pipeline in `src/train.py` evaluates:

- Logistic Regression
- Random Forest
- Gradient Boosting

Models are evaluated using cross-validation on the training data.

### MLflow Experiment Tracking

MLflow is used to track:

- Training experiments and runs.
- Model evaluation metrics.
- Model artifacts and versions.
- Candidate and Champion model information.

This provides experiment traceability and supports model management.

### Model Promotion Gate

The promotion logic is implemented in:

- `src/promotion_gate.py`
- `src/promote.py`

The promotion gate compares a candidate model's cross-validation F1 score against the current Champion model.

The minimum required improvement is configured through:

```python
MIN_GAIN = 0.005
```

**Promotion outcomes:**

| Exit Code | Meaning |
|---|---|
| `0` | Candidate promoted, or initial Champion registered. |
| `3` | Promotion blocked; existing Champion remains unchanged. |
| Other | Execution or validation error. |

The gate helps prevent a candidate from replacing the Champion when it does not meet the configured improvement requirement.

## 4. LLM Evaluation & Model Selection

**Responsible team member: Taimaa Faisal**

This component evaluates the diabetes assistant's responses and supports the selection of a suitable lightweight language model.

### Model Selection

- Lightweight language models were evaluated for the diabetes assistant.
- `qwen2.5:1.5b` is configured as the deployed model in the Kubernetes deployment.
- Model selection considers response quality and expected assistant behavior.

### Why Ollama instead of vLLM

The project runs on a local minikube cluster without a GPU. Ollama runs small quantized models on CPU, downloads them with one command and supports tool calling. vLLM is mainly built for high-throughput GPU serving, which this academic workload does not need. The trade-off is lower throughput when many requests arrive together; vLLM should be reconsidered if GPU nodes and concurrent traffic are added. No Ollama versus vLLM benchmark was run.

### Golden-Set Evaluation

A predefined golden test set is used to evaluate the assistant across different interaction scenarios:

| Scenario Category | Evaluation Objective |
|---|---|
| Tool-related scenarios | Check the assistant's handling of tool-based requests. |
| Missing-information scenarios | Evaluate how the assistant responds when required information is unavailable. |
| General-information scenarios | Evaluate responses to diabetes-related questions. |

The evaluation checks expected keywords and required or forbidden response elements.

### Evaluation Workflow

The implementation is located in `llm_eval/evaluate.py`.

The workflow:

1. Loads the configured evaluation cases.
2. Identifies the deployed model configuration.
3. Runs the test cases against the model.
4. Evaluates responses against predefined criteria.
5. Collects and reports evaluation results.
6. Compares results against the configured baseline.

### CI Integration

LLM evaluation is integrated into the GitHub Actions workflow.

The evaluation job acts as a quality gate. If it fails, dependent build and deployment stages are blocked according to the workflow dependencies.

### Evaluation Artifacts

| File | Purpose |
|---|---|
| `llm_eval/evaluate.py` | Golden-set evaluation and baseline gate logic. |
| `evaluation/results/evaluation_report.json` | Evaluation results report. |
| `MODEL_MEMO.md` | Model selection notes and findings. |
| `run_taimaa.ps1` | Local helper script. |

## 5. FastAPI Prediction Service

The project provides a REST API for serving diabetes predictions.

The application is implemented in the `src/` directory and uses Pydantic validation for incoming prediction requests.

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Checks service and model readiness. |
| `POST` | `/predict` | Returns a diabetes prediction and probability. |

### Run the API Locally

```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000
```

The interactive API documentation is available at:

```text
http://localhost:8000/docs
```

## 6. Testing

Automated testing is implemented using **pytest**.

The test suite covers implemented project components, including API behavior and machine learning functionality.

Run the tests with:

```bash
python -m pytest -v
```

Testing is also incorporated into the automated CI workflow to validate changes.

## 7. Docker & Containerization

Docker is used to package the application and its runtime dependencies into a container.

The project includes:

- A multi-stage `Dockerfile`.
- A `.dockerignore` file to exclude unnecessary build-context files.
- Container-based application execution.

Build the Docker image:

```bash
docker build -t diabetes-api .
```

Run the container:

```bash
docker run -p 8000:8000 diabetes-api
```

## 8. CI/CD & GitOps

GitHub Actions automates important stages of the development and delivery workflow.

The pipeline includes:

1. Automated testing.
2. LLM evaluation.
3. Machine learning pipeline validation.
4. Docker image building.
5. Security scanning.
6. Image publishing.
7. GitOps configuration updates.

Workflow definitions are maintained under:

```text
.github/workflows/
```

Job dependencies are used to ensure that required validation stages pass before dependent build and deployment stages proceed.

## 9. Kubernetes Deployment

Kubernetes is used to manage the deployed application.

The deployment manifests are maintained in:

```text
k8s/
```

The deployment configuration includes Kubernetes resources such as the application Deployment and Service.

The project also integrates **Argo CD** for GitOps-based deployment management.

### Check Kubernetes Resources

```bash
kubectl get pods
kubectl get services
kubectl get deployments
```

### Access the Application

Port forwarding can be used to access the service locally:

```bash
kubectl port-forward svc/diabetes-api 8000:8000
```

## 10. Project Structure

```text
.
├── .github/
│   └── workflows/                 # CI/CD and GitOps workflows
├── data/
│   └── diabetes.csv               # Diabetes dataset
├── evaluation/
│   └── results/                   # Evaluation reports
├── llm_eval/                      # LLM evaluation implementation
├── k8s/                           # Kubernetes manifests
├── models/                        # Exported Champion model
├── src/                            # Training, promotion, export, and API
├── tests/                          # Automated tests
├── ARCHITECTURE.md                # System architecture
├── RUNBOOK.md                     # Operational instructions
├── COST.md                        # Infrastructure cost analysis
├── MODEL_MEMO.md                  # LLM model selection notes
├── run_taimaa.ps1                 # Local helper script
├── Dockerfile                     # Multi-stage container build
├── requirements.txt               # Runtime dependencies
├── requirements-dev.txt           # Development dependencies
└── README.md                      # Project documentation
```

## 11. Project Documentation

The project includes additional documentation describing its architecture, operation, and infrastructure considerations.

| Document | Description |
|---|---|
| `README.md` | Project overview, components, and setup instructions. |
| `ARCHITECTURE.md` | System architecture and component interactions. |
| `RUNBOOK.md` | Startup, operational checks, and rollback instructions. |
| `COST.md` | Infrastructure and cost considerations. |
| `MODEL_MEMO.md` | LLM model selection notes and evaluation findings. |

## 12. Known Limitations

- MLflow currently uses a local SQLite backend (`mlflow.db`) rather than a centralized shared tracking server.
- Model promotion primarily uses cross-validation F1 as its comparison metric.
- The configured promotion threshold (`0.005`) may be smaller than the cross-validation standard deviation, so small improvements may not represent meaningful performance gains.
- The committed Champion model is exported manually; CI validates the pipeline but does not automatically overwrite the committed model.
- LLM evaluation depends on the configured model and runtime availability.
- The system is an academic project and should not be considered a replacement for professional medical diagnosis.

## 13. Team Contributions

The project was developed collaboratively, with each team member contributing to different parts of the system.

| Team Member | Main Responsibilities |
|---|---|
| **Taimaa Faisal** | Machine learning model training, MLflow tracking, promotion gate, gate tests, LLM evaluation, model selection, and evaluation documentation. |
| **Ruaa** | FastAPI prediction service, Pydantic request validation, and API tests. |
| **Hala** | Testing suite, multi-stage Dockerfile, and Docker configuration through `.dockerignore`. |
| **Rawd Shatnawi** | CI/CD and GitOps pipeline (GitHub Actions, Argo CD), and Ollama LLM serving on minikube connected to the agent. |
| **Rawan Altheeb** | Kubernetes deployment, Ollama setup, Argo CD GitOps, Prometheus & Grafana monitoring, SLO alerts, ARCHITECTURE, RUNBOOK, and COST documentation. |

---

**Course:** AI381 – MLOps

**Project:** Diabetes Prediction & MLOps System
