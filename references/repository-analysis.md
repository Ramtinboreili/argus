# Repository Discovery & Deep Analysis

## 1. Inventory pass
Run `scripts/repository-inventory.py`. Then verify by reading — the script detects signals, not truth.

Capture:
- Directory tree to depth 3 with purpose of each top-level dir.
- Languages (by file count/LOC), frameworks, package managers, lockfiles.
- Monorepo layout: workspaces (`package.json#workspaces`, `pnpm-workspace.yaml`, `go.work`, Cargo workspace, Maven/Gradle modules, `pyproject` packages, Nx/Turborepo/Bazel).
- Deployables: services, frontends, workers, CLIs, libraries, jobs.
- Config: env files (names only), config loaders, feature flags, API specs (OpenAPI, GraphQL, protobuf, AsyncAPI).
- Infra: Dockerfile*, compose*, K8s/Helm/Kustomize, Terraform/Pulumi/CDK/Ansible, CI configs, monitoring configs.
- Excluded: `node_modules`, `vendor`, `.venv`, `dist`, `build`, `target`, generated code, large binaries, datasets. **List each with reason.**

## 2. Entry-point identification
Per ecosystem, look at: `main`/`__main__`, `app.py`/`wsgi`/`asgi`, `manage.py`, `index.ts/js`, `server.*`, `cmd/*/main.go`, `src/main/java` `@SpringBootApplication`, `Program.cs`, `bin/*`, Procfile, Dockerfile `CMD/ENTRYPOINT`, K8s `command/args`, `package.json#scripts`, `pyproject` scripts/entry-points, Makefile targets, systemd units.

## 3. Startup trace (per deployable)
Order of: config load → logging init → DB/cache connect → migrations → dependency wiring (DI container) → middleware/router registration → background workers/schedulers → listener start → health endpoints. Cite file:line for each step you verified.

## 4. Deep-read priorities
1. Entry points and bootstrap/wiring.
2. Route/handler/controller registrations (enumerate real endpoints from code; do not invent).
3. Auth/authz middleware and policy checks.
4. Data access layer, models, migrations.
5. Background jobs, queues, schedulers, event handlers.
6. External clients (HTTP/gRPC/SDK wrappers).
7. Error handling, retries, timeouts.
8. Shared libs and their consumers (dependency direction).

## 5. Progressive analysis for large repos
- Tier 0: manifests, configs, README (README is a lead, not evidence).
- Tier 1: entry points and wiring per deployable.
- Tier 2: critical paths (top 3–5 user-facing or business flows).
- Tier 3: sampled modules; state sampling method.
- Track status in `.argus/progress.md`: `path | tier | status | notes`. Don't re-read analyzed files.

## 6. Module activation matrix
| Signal (verify in code/config) | Activates |
|---|---|
| Dockerfile, compose | docker-analysis |
| `kind:` K8s resources, Chart.yaml, kustomization.yaml | kubernetes-analysis |
| `.gitlab-ci.yml`, `.github/workflows`, Jenkinsfile, etc. | cicd-analysis |
| LLM SDK/API calls, prompts, embeddings, vector DB clients, agent frameworks | ai-architecture |
| Training code, MLflow/W&B/DVC/Kubeflow/SageMaker, model registry, feature store | mlops-analysis |
A dependency listed but never imported is a *weak* signal: note it as "declared, no usage found".

## 7. Output
Fills `templates/repository-overview.md`, technology stack, service inventory, repository structure. Include an **Analysis Coverage** table: area, depth (full/partial/sampled/not analyzed), reason.
