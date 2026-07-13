# Kubernetes Multi-Service Todo App

A small Todo REST API deployed on Kubernetes with a Postgres database and a
Redis cache in front of it. Built to practice Deployments, Services,
ConfigMaps, Secrets, Ingress, and a Docker-based CI/CD pipeline.

## Architecture

```
Client → Ingress → flask-service → flask-api (2 replicas)
                                       ├── postgres-service → postgres
                                       └── redis-service → redis
```

## Tech stack

- Flask + SQLAlchemy (REST API)
- PostgreSQL (data store)
- Redis (30s response cache)
- Docker
- Kubernetes (Deployments, Services, ConfigMap, Secret, Ingress)
- GitHub Actions (CI/CD → Docker Hub)

## Local setup with Minikube

1. Start the cluster and enable the ingress addon:
   ```bash
   minikube start
   minikube addons enable ingress
   ```

2. Build the image directly inside Minikube's Docker daemon (skips pushing to a registry for local testing):
   ```bash
   eval $(minikube docker-env)
   docker build -t flask-api:latest ./app/flask-api
   ```

3. In `k8s/flask-deployment.yaml`, temporarily set the image to `flask-api:latest`
   and `imagePullPolicy: Never` so it uses the local image.

4. Apply the manifests:
   ```bash
   kubectl apply -f k8s/
   ```

5. Check everything's running:
   ```bash
   kubectl get pods
   kubectl get svc
   ```

6. Add `todo.local` to your hosts file pointing at `minikube ip`, then hit:
   ```bash
   curl http://todo.local/todos
   ```

## API endpoints

| Method | Endpoint          | Description       |
|--------|-------------------|--------------------|
| GET    | /health            | health check       |
| GET    | /todos             | list all todos     |
| POST   | /todos             | create a todo      |
| PUT    | /todos/<id>        | update a todo      |
| DELETE | /todos/<id>        | delete a todo      |

## CI/CD

On every push to `main` that touches `app/flask-api/`, GitHub Actions builds
the Docker image and pushes it to Docker Hub. Add these repo secrets first:

- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`

## Notes / next steps

- `postgres-deployment.yaml` uses `emptyDir` for storage, so data doesn't
  persist across pod restarts. Swap in a PersistentVolumeClaim for real use.
- `secret.yaml` has demo base64 values checked in for convenience — in a real
  project, create secrets with `kubectl create secret` instead of committing themm.
- A Helm chart wrapping these manifests is a natural next addition.
