# Cost Estimation — AI381 Diabetes ML Service

Prices are in USD, checked in December 2026. Verify them with the provider before use.

## 1. Current Setup (minikube)

| Item | Monthly cost |
|---|---|
| minikube on a local machine | $0 |
| GitHub Actions and GHCR (public repository and image) | $0 |
| MLflow (local SQLite) | $0 |
| LLM (self-hosted Ollama, `qwen2.5:1.5b`) | $0 in API fees |
| Argo CD, Prometheus, Grafana (open source) | $0 |
| **Total** | **$0** (hardware and electricity not included) |

## 2. Cluster Sizing

| Workload | Memory requested | Memory limit |
|---|---|---|
| API (2 replicas) | 512Mi | 1Gi |
| Ollama | 1Gi | 4Gi |
| Monitoring, Argo CD, system (assumed, not measured) | about 2-3Gi | - |

One node with **4 vCPU and 8 GB RAM** is the practical minimum. A 2 GB node cannot run this stack.

## 3. Cloud Estimate (DigitalOcean Kubernetes)

| Item | Monthly cost |
|---|---|
| Control plane (without high availability) | $0 |
| 1 Basic node, 4 vCPU / 8 GB | $48 |
| 10 GiB volume for the Ollama model ($0.10 per GiB) | $1 |
| Load balancer (only if the API is made public) | $12 |
| **Total** | **about $61** |

Optional additions:

| Item | Extra monthly cost |
|---|---|
| Second node (survives a node failure) | +$48 |
| Managed PostgreSQL for MLflow | +about $15 |
| Volumes for Prometheus and Grafana data | +$0.10 per GiB |

With a second node and PostgreSQL the total is about **$124**.

## 4. LLM Cost

Ollama runs inside the cluster, so there is no per-token fee. Its cost is the CPU and memory of the node. CPU inference is slow under concurrent load; a GPU node would cost considerably more.

## 5. Ways to Reduce Cost

- Keep using minikube for academic work and demos.
- Delete the cloud cluster, load balancer and volumes after a demo.
- Run 1 API replica in non-production environments.
- Set a Prometheus retention limit.
