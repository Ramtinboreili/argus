# Observability, Security & Reliability

Never print secret values. Do not run scanners/exploits; static reading only unless user authorizes specific tools.

## Observability
Logging (library, format, structured?, levels, destinations, sensitive-data masking, correlation/request IDs); metrics (Prometheus client, exporters, ServiceMonitor, StatsD, OTel); tracing (OTel, Jaeger, Zipkin, propagation); health endpoints (liveness vs readiness semantics); alert rules (Prometheus rules, Alertmanager, Grafana dashboards-as-code); error reporting (Sentry etc.); SLO definitions. Report gaps as "no evidence found in repo" (config may live elsewhere).

## Security
- AuthN: mechanisms (JWT, sessions, OAuth/OIDC, API keys, mTLS), where enforced, token validation details (alg, expiry, audience).
- AuthZ: RBAC/ABAC/policy engines; unprotected routes list (verified from route + middleware analysis).
- Input validation, output encoding, SQL construction (parameterized?), file upload, SSRF-prone fetchers, deserialization, shell exec usage, CORS/CSRF, security headers, rate limiting.
- Secrets: where they come from (env, files, vault, K8s Secret, SOPS/sealed-secrets), committed-secret locations (**path + key name only**; patterns like private key headers, `AKIA…`, tokens). `.env` files tracked in git → finding.
- Container/K8s security: see docker/k8s modules (RBAC breadth, privileged, hostPath, NetworkPolicy absence).
- Supply chain: lockfiles present, pinned versions, known-vulnerable versions only if confirmable from the manifest data you have (don't claim CVEs from memory without stating confidence; recommend running an SCA tool).
- Exposed ports/public ingress.

## Reliability
SPOFs (single replica, single DB, single AZ — as declared); HA config; failure scenarios per dependency (what happens if DB/cache/queue/LLM provider is down); retries/backoff/jitter, timeouts, circuit breakers, bulkheads, idempotency, graceful shutdown, queue DLQs; backup/DR (RPO/RTO if stated); scaling limits (stateful components, locks, in-memory state, sticky sessions).

## Output
Fills observability.md, security.md, reliability.md, troubleshooting.md (troubleshooting only from evidence: documented commands, log locations, health endpoints; no invented runbooks — mark suggestions Recommended).
