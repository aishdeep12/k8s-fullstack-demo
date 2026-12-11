# k8s-fullstack-demo

A tiny two-tier app for learning Kubernetes end to end: separate **frontend** and **backend** pods
that talk to each other, a **CI/CD** pipeline that deploys on every `git push`, and **monitoring**.

```
 Browser ──> Traefik Ingress ──> frontend Service ──> frontend pods (nginx, x2)
                                                          │  /api/*  →  http://backend:8000
                                                          ▼
                                           backend Service ──> backend pods (FastAPI, x2)
                                                          ▲
                                     Prometheus scrapes /metrics; Grafana shows dashboards

 git push ──> GitHub Actions: test → build & push images to ghcr.io → bump tags in k8s/
                                                                          │
                                       Argo CD (in your cluster) watches k8s/ and deploys it
```

## What's in here

| Path | What it is |
| --- | --- |
| `backend/` | FastAPI API: `/api/quote`, `/api/info`, `/healthz`, `/metrics` + tests + Dockerfile |
| `frontend/` | Static page + nginx config that forwards `/api/*` to the `backend` Service |
| `docker-compose.yml` | Run both containers on your laptop without Kubernetes |
| `k8s/` | Deployments, Services, Ingress, Kustomization (what Argo CD deploys) |
| `.github/workflows/ci-cd.yml` | CI/CD pipeline |
| `argocd/application.yaml` | Tells Argo CD to deploy the `k8s/` folder |
| `cluster/` | kind cluster config + Traefik ingress settings |
| `monitoring/` | Prometheus/Grafana settings, backend ServiceMonitor, alert rules |

## Steps (do them in order)

1. Install tools: Docker Desktop, git, kind, kubectl, Helm, k9s
2. Run it locally with `docker compose up --build` → http://localhost:8080
3. Create the GitHub repo and push
4. Watch CI/CD run; make the two ghcr.io packages public
5. Create the kind cluster and install Traefik
6. Install Argo CD and point it at this repo → the app deploys
7. Open the app and prove frontend ↔ backend communication
8. Monitoring: kubectl, k9s, metrics-server, Prometheus + Grafana, alerts
9. Change code → push → watch it roll out by itself; roll back
10. (Optional) Deploy the same app to OpenShift
