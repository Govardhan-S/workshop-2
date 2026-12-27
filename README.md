# Pocket Ledger — Expense Tracker

Pocket Ledger is a small personal expense tracker built with Flask. Add an expense with a description, amount in INR, category, and date; review recent entries; remove entries; and see this month's and all-time spending totals.

The app uses SQLite and is intended for local or single-user demo use. It does not include user accounts or authentication.

## Local development

Run it with Docker Compose:

```bash
docker compose up --build
```

Open:

```text
http://localhost:5000/
```

Compose stores the database in a named Docker volume so entries survive container rebuilds.

## Docker build

```bash
docker build -t flask-k8s-app .
```

The image build checks Python syntax and runs the app's tests.

## Kubernetes deploy

With a local cluster such as Docker Desktop Kubernetes:

```bash
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
```

The deployment uses a persistent volume claim for the SQLite database and runs one replica, since multiple app replicas must not write to separate SQLite files. The app is reachable at:

```text
http://localhost:30007/
```

## Local CI/CD workflow

This repository includes a GitHub Actions workflow at `.github/workflows/local-cicd.yml`.

It will:

1. Check out the code
2. Build the Docker image, install dependencies, and run the syntax check and app tests
3. Push the image to GitHub Container Registry (GHCR) using the workflow's `GITHUB_TOKEN`
4. Apply the Kubernetes manifests to the local cluster
5. Wait for rollout completion

### GHCR and local cluster setup

The workflow needs `contents: read` and `packages: write` permissions, which are declared in the workflow. No Docker Hub credentials are needed.

GHCR packages are private by default. For the local Kubernetes cluster to pull the image, either make the `flask-k8s-app` package public in GitHub's package settings, or configure a Kubernetes `imagePullSecret` with a GitHub token that has `read:packages` access.

The workflow uses a self-hosted runner and assumes a local Kubernetes context such as Docker Desktop Kubernetes is available on that machine.
