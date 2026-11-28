# Database, Networking & Infrastructure

## Database
Engines (from drivers, connection strings' scheme, compose/K8s images). Schema: migrations (Alembic, Flyway, Liquibase, Prisma, Django, Rails, Knex, goose), ORM models, SQL DDL, `.prisma`, GraphQL/Mongo schemas. Build **ERD** (`erDiagram`) only from actual schema definitions — never guess columns. Document: connection config source, pooling settings, transaction handling, read replicas/replication (declared), persistence (volume/PVC/managed), backup/restore (scripts, CronJobs, operator config), migration run strategy (on start / job / manual), cache (Redis/Memcached: usage patterns, TTLs, eviction), search indexes, object storage.

## Networking
Internal comms matrix: source → destination, protocol, port, auth, evidence. External egress (APIs, registries). DNS names/service discovery. Ports table (container, service, host, ingress). Reverse proxy/ingress config (nginx/Traefik/Envoy/Caddy), TLS termination points and cert management (cert-manager, ACME), load balancing, CORS, rate limits, trust boundaries.

## Infrastructure
Provisioning (Terraform/Pulumi/CDK/CloudFormation/Ansible/Bicep): providers, resources (compute, network, storage, DB, IAM), modules, state backend (location only), environments.
Resources: separate **Configured** (requests/limits/instance types in files) from **Estimated** (your reasoning; label Inferred, give basis). Include CPU, memory, GPU, storage, external dependencies, environment requirements.

## Diagrams
ERD; infrastructure diagram; network diagram; storage map.
