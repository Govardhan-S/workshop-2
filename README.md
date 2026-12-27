# Pocket Ledger

Pocket Ledger is a small, single-user expense tracker. Record an expense in INR with a description, category, and date; review the expense history; delete entries; and see monthly and all-time spending totals.

> **Scope:** This is a local/demo app. It has no login or access control. Do not expose it to an untrusted network or use it to store sensitive financial information.

## Features

- Flask web app with a responsive HTML/CSS interface
- Add and delete expenses
- Validate amount, date, category, and description
- Store money as integer paise in SQLite to avoid floating-point rounding
- Show current-month and all-time totals
- Persist the SQLite database in Docker Compose or Kubernetes storage
- Run syntax checks and unit tests as part of the Docker image build

## How the pieces fit together

### Application

- **Flask** handles HTTP requests on port `5000`.
- `GET /` displays the dashboard.
- `POST /expenses` validates and saves a new expense.
- `POST /expenses/<id>/delete` removes an expense.
- **SQLite** stores expenses in the file named by `DATABASE_PATH`. If unset, the app uses `expenses.db` in its working directory.

### Docker

- The **Dockerfile** packages Python, Flask, templates, and static assets into an image.
- The image build runs `compileall` and the `unittest` suite; a failed test makes the build fail.
- **Docker Compose** starts the image and mounts a named volume at `/data`, keeping the database when the container is rebuilt.

### Kubernetes

- The **Deployment** runs the container and mounts a **PersistentVolumeClaim (PVC)** at `/data`.
- The PVC keeps the database when a pod is replaced, subject to the local cluster's storage support.
- SQLite is not a shared multi-replica database. The Deployment uses one replica and the `Recreate` update strategy.
- The **Service** maps service port `80` to container port `5000` and requests NodePort `30007`.
- Some Docker Desktop/WSL2 setups do not expose that NodePort to Windows `localhost`. `kubectl port-forward` is the reliable local access option below.

### CI/CD

The GitHub Actions workflow builds and tests the image, pushes it to **GitHub Container Registry (GHCR)**, applies the Kubernetes manifests, and waits for the Deployment rollout. It uses a **self-hosted runner** because the runner must access the local Docker Desktop Kubernetes cluster.

## Prerequisites

For native Python:

- Python 3.10 or newer

For Docker:

- Docker Desktop (or Docker Engine) with Docker Compose

For Kubernetes:

- Docker Desktop Kubernetes enabled, or another reachable Kubernetes cluster
- `kubectl` installed and configured for that cluster

For GitHub CI/CD:

- A self-hosted GitHub Actions runner on the machine that can access Docker and the Kubernetes context
- The GHCR package must be public for anonymous image pulls, or the cluster needs a suitable `imagePullSecret`

Commands below use PowerShell where Windows paths or environment variables are involved.

## Run with Python

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe app.py
```

Open [http://localhost:5000/](http://localhost:5000/). The database is created as `expenses.db` in the current directory. The `.gitignore` excludes local database files.

Using the virtual environment's Python executable directly avoids needing to activate the environment in PowerShell.

## Run with Docker Compose

Build the image and start the app:

```powershell
docker compose up --build
```

Open [http://localhost:5000/](http://localhost:5000/). Press `Ctrl+C` to stop the foreground process.

To run it in the background and inspect logs:

```powershell
docker compose up --build -d
docker compose logs -f flask
```

Stop the background app:

```powershell
docker compose down
```

The named volume `workshop-2_flask_data` keeps the SQLite database across container rebuilds and `docker compose down`. **The following command permanently deletes the Compose database and its expenses:**

```powershell
docker compose down -v
```

## Build or run the Docker image directly

Build and test the image:

```powershell
docker build -t pocket-ledger:local .
```

Run it with a named database volume:

```powershell
docker run --rm -p 5000:5000 -e DATABASE_PATH=/data/expenses.db -v pocket-ledger-data:/data pocket-ledger:local
```

Open [http://localhost:5000/](http://localhost:5000/). Stop the container with `Ctrl+C`.

Useful image commands:

```powershell
docker images
docker image inspect pocket-ledger:local
```

## Deploy to Kubernetes

### 1. Check the cluster

For Docker Desktop Kubernetes, enable Kubernetes in Docker Desktop and wait until it is running. Then check the context:

```powershell
kubectl config get-contexts
kubectl config use-context docker-desktop
kubectl config current-context
kubectl cluster-info
```

The context must be the same cluster where the app should run.

### 2. Apply the manifests

`deployment.yaml` creates the PVC and the Deployment. `service.yaml` creates the NodePort Service:

```powershell
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl rollout status deployment/flask-deployment --timeout=180s
```

Check the app resources:

```powershell
kubectl get pods -l app=flask -o wide
kubectl get deployment flask-deployment
kubectl get service flask-service
kubectl get pvc flask-data
kubectl get endpointslice -l kubernetes.io/service-name=flask-service
```

### 3. Open the app

Try the NodePort first:

```text
http://localhost:30007/
```

If the browser reports `ERR_CONNECTION_REFUSED`, forward the Service to a local port instead. Run this in PowerShell and leave that window open:

```powershell--
kubectl port-forward --address 127.0.0.1 service/flask-service 5001:80
```

Then open [http://localhost:5001/](http://localhost:5001/). Stop forwarding with `Ctrl+C`. If local port `5001` is already in use, change the left side of the mapping (for example, `5002:80`) and open that port instead.

### Kubernetes troubleshooting commands

```powershell
kubectl describe deployment flask-deployment
kubectl describe pod -l app=flask
kubectl logs deployment/flask-deployment --all-pods=true --tail=100
kubectl get events --sort-by=.metadata.creationTimestamp
kubectl get storageclass
```

- **Pod not ready / `CrashLoopBackOff`:** inspect `kubectl describe pod` and the pod logs.
- **No Service endpoint:** check that the pod is Ready and labeled `app=flask`; the Service selector uses that label.
- **PVC pending:** check that the cluster has a usable default StorageClass with `kubectl get storageclass`.
- **`ImagePullBackOff`:** ensure the image exists in GHCR and is readable by the cluster. GHCR packages are private by default; make this package public for anonymous pulls or configure a Kubernetes `imagePullSecret` with `read:packages` permission. The workflow's `GITHUB_TOKEN` is used to push from Actions; it does not automatically give Kubernetes permission to pull a private package.
- **NodePort refuses the connection:** use the `kubectl port-forward` command above.

## GitHub Actions CI/CD

The workflow is `.github/workflows/local-cicd.yml`. It runs on pushes to `main` and can also be started manually from **GitHub → Actions → Local CI/CD → Run workflow**.

The workflow:

1. Checks out the repository.
2. Builds the Docker image; the build checks syntax and runs app tests.
3. Logs into `ghcr.io` with `GITHUB_TOKEN` and publishes `latest` and commit-SHA image tags.
4. Selects the `docker-desktop` Kubernetes context.
5. Applies `deployment.yaml` and `service.yaml`.
6. Waits for the Deployment rollout.

### Self-hosted runner setup

The runner must be online on a machine with:

- Docker available to the runner account
- `kubectl` installed and configured for `docker-desktop`
- Access to the cluster and to GHCR

Register it through **Repository Settings → Actions → Runners → New self-hosted runner** and follow the Windows commands displayed by GitHub. Keep the runner running. Run it as the same Windows account that has the working Docker and `kubectl` configuration.

The workflow uses `shell: cmd` for its command steps so it does not rely on PowerShell scripts being enabled by the machine's execution policy. It declares `contents: read` and `packages: write`; no Docker Hub secrets are required.

To trigger deployment with a code change:

```powershell
git status
git add app.py templates static tests Dockerfile deployment.yaml service.yaml docker-compose.yml README.md .github/workflows/local-cicd.yml .dockerignore .gitignore
git commit -m "Update Pocket Ledger"
git push origin main
```

The runner must be online when the workflow runs. A successful CI run means the workflow applied the Kubernetes configuration and waited for rollout completion.

## Updating and removing the Kubernetes app

After a new image has been published, re-apply the manifests and wait for the rollout:

```powershell
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
kubectl rollout status deployment/flask-deployment --timeout=180s
```

Remove only the app and Service while keeping the expense database:

```powershell
kubectl delete deployment flask-deployment
kubectl delete service flask-service
```

The PVC `flask-data` remains. **Deleting the PVC permanently deletes the Kubernetes database and expenses:**

```powershell
kubectl delete pvc flask-data
```

## Repository layout

| Path | Purpose |
| --- | --- |
| `app.py` | Flask routes, input validation, and SQLite access |
| `templates/index.html` | Expense tracker page |
| `static/style.css` | Responsive page styling |
| `tests/test_app.py` | Tests for adding, validating, and deleting expenses |
| `requirements.txt` | Python dependencies |
| `Dockerfile` | Image build, syntax check, and test run |
| `docker-compose.yml` | Local Docker run with a persistent named volume |
| `deployment.yaml` | SQLite PVC and Kubernetes Deployment |
| `service.yaml` | Kubernetes NodePort Service |
| `.github/workflows/local-cicd.yml` | Build, publish, and local Kubernetes deployment workflow |
