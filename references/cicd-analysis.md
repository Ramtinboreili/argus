# CI/CD & Software Delivery Analysis

Systems: GitHub Actions (`.github/workflows`), GitLab CI (`.gitlab-ci.yml`, includes), Jenkins (`Jenkinsfile`), CircleCI, Azure Pipelines, Bitbucket, Drone, Tekton, Argo Workflows/CD, Flux, Makefile/shell drivers. Resolve `include:`/reusable workflows/shared libs; note unresolvable remote ones as Unknown.

## Capture
- Triggers (push, PR, tag, schedule, manual, `workflow_dispatch`, `rules/only/except`).
- Stages/jobs, dependencies (`needs`), matrices, runners/executors, caches, artifacts.
- Quality gates: lint, unit/integration/e2e tests, coverage thresholds, SAST/DAST, dependency/secret/container scanning, license checks. State whether they **block** (allow_failure/continue-on-error).
- Build: image builds (tool, registry, tags strategy), package publishing, artifact storage.
- Deploy: target envs, method (kubectl/helm/argo/ssh/terraform), approvals (`environment` protection, `when: manual`), promotion path, rollback mechanism, release/versioning (semver, tags, changelog automation).
- Branching strategy: inferred from triggers/rules; label Inferred.
- Secrets/variables: names and scopes only.
- Automated vs manual steps — make an explicit table.

## Diagrams
CI/CD pipeline flow; build & release architecture; deployment lifecycle; environment promotion workflow.

## Checks (assessment)
Unpinned actions/images; secrets exposed to PR from forks; `pull_request_target` misuse; missing test/scan gates; deploy without approval to prod; no rollback; long-lived credentials vs OIDC; cache poisoning risks; `curl | sh`.
Note: pipeline definitions prove intent, not that runs succeeded.
