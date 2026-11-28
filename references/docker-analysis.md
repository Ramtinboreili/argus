# Docker & Containerization Analysis

Activate only if Dockerfile*/compose*/devcontainer/Containerfile exists.

## Per Dockerfile
Base image(s) + tag/digest pinning; stages and what each does; build args; ENV; WORKDIR; COPY scope (is `.dockerignore` present?); installed packages; USER (root?); EXPOSE; HEALTHCHECK; ENTRYPOINT/CMD (exec vs shell form); VOLUME; labels; layer ordering/cache efficiency; secrets handling (`--mount=type=secret` vs ARG/ENV).

## Per Compose file
Services, `build` vs `image`, ports (host:container), `depends_on` (+ conditions), networks, volumes (named vs bind), env/env_file (names only), healthchecks, restart policy, `deploy.resources`/`mem_limit`/`cpus`, GPU `deploy.resources.reservations.devices`, profiles, overrides (`compose.override.yml`, `-f` chains), `extends`, secrets/configs.

## Document
- How each image is built (context, target, args) and by what (CI job, Makefile).
- How each container starts (entrypoint chain, migrations on start?).
- Communication: service names on networks, ports, protocols.
- Dependencies and start ordering — distinguish *start order* (`depends_on`) from *readiness* (healthcheck condition).
- Persistence: named volumes, bind mounts, what data lives where.
- Env-specific configuration: env files, overrides, profiles.
- Reproduction steps (only commands implied by repo files; mark as derived).

## Diagrams
- Docker deployment architecture (host, networks, containers, volumes, published ports).
- Compose service topology (dependency edges).
- Container network diagram.
- Volume/storage map.
- Build workflow (source → stages → image → registry).

## Assessment checks (Recommended section, kept separate)
Unpinned `latest`; root user; secrets in ENV/ARG; missing healthcheck; no resource limits; `COPY . .` without dockerignore; dev tools in final image; no multi-stage where it would help; exposed DB ports on host; `privileged`/`docker.sock` mounts; writable root FS.

Never invent Docker config. Separate **Actual configuration** from **Recommended improvements** in headings.
