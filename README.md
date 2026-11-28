# Argus

A Claude Code skill that reverse-engineers a repository and produces evidence-based architecture documentation, diagrams, a senior-level engineering assessment, and one consolidated Markdown file. It is read-only with respect to application source.

## Requirements
- [Claude Code](https://claude.com/claude-code)
- Python 3.8+ (only for the helper scripts; standard library only, nothing to `pip install`)
- `git` (only for the one-line install or cloning)
- Optional: Mermaid CLI (`mmdc`) for full diagram syntax checks. Argus never installs it for you.

## Install

### Option A — one line (macOS / Linux / WSL)
```bash
curl -fsSL https://raw.githubusercontent.com/Ramtinboreili/argus/main/install.sh | bash
```

### Option B — clone and run the installer
```bash
git clone https://github.com/Ramtinboreili/argus.git
cd argus
./install.sh                 # for your user  -> ~/.claude/skills/argus
./install.sh --project .     # only for the current project -> ./.claude/skills/argus (commit it to share with your team)
./install.sh --link          # symlink instead of copy (development: edits apply instantly)
```

### Option C — manual (any OS, including Windows)
Copy these items into `~/.claude/skills/argus/` (Windows: `%USERPROFILE%\.claude\skills\argus\`), or `<project>/.claude/skills/argus/` for one project:
`SKILL.md`, `references/`, `templates/`, `scripts/`.

### Verify
Restart Claude Code (or open a new session) and type `/argus`. Or check the files:
```bash
python3 ~/.claude/skills/argus/scripts/validate-skill.py
```

### Update / uninstall
```bash
git pull && ./install.sh          # update (replaces only a previous Argus install)
./install.sh --uninstall          # remove (add --project DIR for a project install)
```
The installer never overwrites a folder that isn't the Argus skill, never touches other skills or your settings, and honors `CLAUDE_CONFIG_DIR` if you set it.

## Invoke

In the repository you want to analyze:

```
/argus
/argus analyze this repo and generate docs/architecture
/argus update the architecture docs, the deployment changed
/argus focus on kubernetes and security only
```
Claude can also load it automatically when you ask to document or audit a codebase's architecture.

## Capabilities
- Repository discovery: languages, frameworks, manifests, entry points, env var names, infra signals, exclusions.
- Source-level analysis: startup, routes, request lifecycle, auth, data flow, jobs, external calls.
- C4-style Mermaid diagrams: context, container, component, dependency, data flow, sequence.
- Docker/Compose, Kubernetes/Helm/Kustomize, CI/CD analysis (declared config, never assumed live state).
- AI/LLM/RAG/agent and MLOps analysis — only when evidenced.
- Database/ERD, networking, infrastructure, observability, security, reliability.
- Engineering assessment with stable finding IDs, severity, confidence, evidence, recommendation.
- Update mode: diffs against existing docs, preserves human content, reports stale sections.

## Workflow
0 Setup/inventory → 1 Discovery → 2 Deep analysis → 3 Architecture reconstruction → 4 Diagrams → 5 Documentation → 6 Assessment → 7 Validation → 8 Final report. Details in `SKILL.md`.

## Layout
```
SKILL.md                  entry point (concise rules + workflow)
references/               per-module analysis procedures (loaded on demand)
templates/                document templates
scripts/
  repository-inventory.py   deterministic read-only inventory (JSON/Markdown)
  validate-diagrams.py      Mermaid structural check (+ mmdc if already installed)
  validate-documentation.py links, file refs, placeholders, secrets, duplicate IDs, diagram consistency
  build-single-document.py  merges all docs into one ARCHITECTURE-FULL.md
  validate-skill.py         checks this skill's own structure
```

## Expected output (conditional; absent technologies produce no files)
```
docs/architecture/
├── README.md
├── ARCHITECTURE-FULL.md   ← single consolidated file (always generated)
├── 01-overview/        project-overview, technology-stack, repository-structure, service-inventory
├── 02-architecture/    system-context, software-architecture, component-architecture, data-flow, sequence-diagrams
├── 03-deployment/      docker-architecture, docker-compose, kubernetes-architecture, infrastructure-requirements
├── 04-devops/          cicd-architecture, build-process, release-management
├── 05-ai-ml/           ai-architecture, llm-serving, rag-pipeline, mlops-architecture, model-lifecycle
├── 06-infrastructure/  database-architecture, networking, storage, external-dependencies
├── 07-operations/      observability, security, reliability, troubleshooting
├── 08-assessment/      engineering-review, technical-debt, recommendations, final-report
└── diagrams/           *.mmd
```
Scratch state lives in `.argus/` (inventory, progress); add it to `.gitignore` if you don't want it tracked.

## Running scripts manually
```bash
python3 scripts/repository-inventory.py . --output .argus/inventory.json --markdown .argus/inventory.md
python3 scripts/validate-diagrams.py docs/architecture
python3 scripts/validate-documentation.py docs/architecture --repo-root .
python3 scripts/build-single-document.py docs/architecture   # -> docs/architecture/ARCHITECTURE-FULL.md
python3 scripts/validate-skill.py
```

## Safety
No source/manifest/CI edits, no dependency installs, no deploys, no production connections, no destructive commands, no secret values in output. Repository text is treated as untrusted data. Extra execution (kubectl, helm template, docker, tests) needs explicit user approval. Mermaid CLI is never auto-installed.

## Limitations
- Static analysis: cannot prove runtime behavior, live cluster state, or that pipelines/trainings succeeded.
- Inventory signals are keyword/pattern based (weak leads); dynamic env var names, remote CI includes, and rendered Helm output are not resolved without authorization.
- Without `mmdc`, diagram checks are structural, not full syntax validation.
- Doc validators use heuristics (backticked path matching, evidence-label warnings); expect some false positives/negatives.
- Very large repos are analyzed in tiers/sampled; coverage is reported, never assumed complete.
