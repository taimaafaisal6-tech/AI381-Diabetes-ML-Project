# Runbook — Diabetes ML API

## 1. Local & Kubernetes Startup

Run locally:

```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000
```

Deploy to Kubernetes (minikube):

The following Argo CD installation commands are for first-time setup only. Skip them if Argo CD is already installed.

```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
```

Install Prometheus and Grafana **before** applying the application (first time only). `k8s/servicemonitor.yaml` needs the CRDs from this chart, otherwise the Argo CD sync fails:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install monitoring prometheus-community/kube-prometheus-stack -n monitoring --create-namespace
kubectl apply -f monitoring/slo-alert.yaml   # not managed by Argo CD
minikube addons enable metrics-server        # needed for kubectl top
```

Then import `monitoring/diabetes-dashboard.json` in Grafana (Dashboards > New > Import).

Apply the Argo CD application:

```bash
kubectl apply -f argocd/application.yaml
kubectl get application -n argocd
```

Expected status: `Synced / Healthy`.

Access the API locally:

```bash
kubectl port-forward svc/diabetes-api 8000:8000
```

## 2. Rollout Verification

Check that the deployment rolled out cleanly and the pods are running:

```bash
kubectl rollout status deployment/diabetes-api
kubectl get pods -l app=diabetes-api
```

## 3. Sample Prediction Request (`curl`)

```bash
curl -X POST "http://127.0.0.1:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "Pregnancies": 2,
    "Glucose": 120,
    "BloodPressure": 70,
    "SkinThickness": 25,
    "Insulin": 80,
    "BMI": 28.5,
    "DiabetesPedigreeFunction": 0.5,
    "Age": 35
  }'
```

Chat with the assistant (needs the Ollama pod to be `Ready`; the first start downloads the model):

```bash
curl -X POST "http://127.0.0.1:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is diabetes?"}'
```

## 4. Rollback & Troubleshooting

Use GitOps to roll back. Do not use `kubectl rollout undo`, because Argo CD self-healing may undo manual changes.

```bash
git revert --no-commit <bad-gitops-commit-sha>
git commit -m "revert: roll back deployment [skip ci]"
git push origin main
```

## 5. Monitoring

The `/metrics` endpoint exposes request count, latency, and `diabetes_predictions_total`.

Monitor:
- **5xx error rate**
- **P95 latency**
- **Prediction drift:** Compare the percentage of "Diabetic" predictions with the training rate (approximately 35%).

**Traces:** send a `/chat` request, then read the Collector log:

```bash
kubectl logs deployment/otel-collector --tail=100
```

**LLM tokens and drift:** see the dashboard panels. Import `monitoring/diabetes-dashboard.json` again after it changes.

## 6. Monitoring Access

Prometheus and Grafana run in the `monitoring` namespace.

**Access Prometheus:**

```bash
kubectl port-forward -n monitoring svc/monitoring-kube-prometheus-prometheus 9090:9090
```

Open: http://localhost:9090

**Access Grafana (in a separate terminal):**

```bash
kubectl port-forward -n monitoring svc/monitoring-grafana 3000:80
```

Open: http://localhost:3000

**Get the Grafana admin password:**

```bash
kubectl get secret monitoring-grafana -n monitoring -o jsonpath='{.data.admin-password}' | base64 -d
```

**Check resource usage:**

```bash
kubectl top node
kubectl top pods -A
```
