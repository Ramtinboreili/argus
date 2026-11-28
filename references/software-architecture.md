# Software Architecture Reverse Engineering

Describe what exists; name patterns only after evidence.

## Analyze
- **Style**: monolith / modular monolith / microservices / serverless / event-driven / pipeline / plugin. Evidence: deployables, build boundaries, comms between them, shared DB or not.
- **Internal structure**: layered, clean/hexagonal (ports/adapters, domain with no framework imports), MVC, CQRS, etc. Test by checking *dependency direction* via imports.
- **Components**: responsibility (one sentence), public interface, dependencies in/out, owner of data.
- **Dependency graph**: derive from imports/package manifests. Identify cycles, god modules, high fan-in (shared), high fan-out (orchestrators).
- **Communication**: sync (HTTP/gRPC/GraphQL), async (queues, topics, events, webhooks), shared DB, files. Record protocol, direction, payload type, auth.
- **Data ownership**: which component writes which tables/collections/buckets.
- **Patterns**: repository, factory, strategy, observer, saga, outbox, circuit breaker... only if code demonstrates.
- **Critical paths**: top flows from entry to persistence/external call.
- **Cross-cutting**: authN/Z, validation, logging, config, error mapping, caching, transactions.
- **Coupling/cohesion**: note concrete examples with file refs.

## Diagrams (Mermaid, C4-oriented)
1. **System Context** — `flowchart` or `C4Context`: system, users/actors, external systems.
2. **Container** — deployable units, datastores, queues, protocols on edges.
3. **Component** — per important container, internal modules.
4. **Application dependency** — module import graph (simplified).
5. **Data flow** — data moving between stores/services, with trust boundaries when known.
6. **Sequence** — 2–5 important flows (e.g. login, main write path, async job).
7. **Business workflow** — only if domain states/transitions exist in code.

Prefer `flowchart`/`sequenceDiagram`/`erDiagram`/`stateDiagram-v2` for portability; use `C4Context/C4Container` only if renderer support is acceptable (state which). Each diagram: title, legend if shapes encode meaning, ≤ ~25 nodes (split otherwise), edge labels with protocol.

## Evidence
Each component/edge gets a source reference. Components inferred only from deps/config: label `Inferred`.
