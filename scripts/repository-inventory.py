#!/usr/bin/env python3
"""Argus repository inventory: deterministic, read-only, stdlib-only.

Detects technology *signals* (not proof). Never prints secret values; env vars
are reported by name only. Does not follow symlinks, execute code or use network.

Usage: repository-inventory.py ROOT [--output inv.json] [--markdown inv.md]
                               [--max-depth N] [--max-file-bytes N]
"""
import argparse, json, os, re, sys
from collections import Counter, defaultdict

EXCLUDE_DIRS = {
    ".git": "VCS metadata", "node_modules": "dependencies", "vendor": "vendored dependencies",
    ".venv": "virtualenv", "venv": "virtualenv", "env": "virtualenv?", "__pycache__": "bytecode",
    "dist": "build output", "build": "build output", "target": "build output", ".next": "build output",
    ".nuxt": "build output", "out": "build output", ".tox": "tooling cache", ".mypy_cache": "tooling cache",
    ".pytest_cache": "tooling cache", ".gradle": "tooling cache", ".idea": "IDE", ".vscode": "IDE",
    "coverage": "reports", ".terraform": "provider cache", ".argus": "argus scratch", "bower_components": "dependencies",
    "site-packages": "dependencies", ".cache": "cache",
}
GENERATED_HINTS = ("_pb2.py", ".pb.go", ".min.js", ".generated.", "_generated.", ".designer.cs")
LANG = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
        ".ts": "TypeScript", ".tsx": "TypeScript", ".go": "Go", ".java": "Java", ".kt": "Kotlin", ".scala": "Scala",
        ".rs": "Rust", ".rb": "Ruby", ".php": "PHP", ".cs": "C#", ".c": "C", ".h": "C/C++", ".cpp": "C++", ".cc": "C++",
        ".swift": "Swift", ".sh": "Shell", ".bash": "Shell", ".ps1": "PowerShell", ".sql": "SQL", ".r": "R",
        ".ex": "Elixir", ".exs": "Elixir", ".dart": "Dart", ".lua": "Lua", ".vue": "Vue", ".svelte": "Svelte",
        ".tf": "Terraform", ".ipynb": "Jupyter", ".proto": "Protobuf", ".graphql": "GraphQL"}
MANIFESTS = {
    "package.json": "npm", "package-lock.json": "npm-lock", "yarn.lock": "yarn-lock", "pnpm-lock.yaml": "pnpm-lock",
    "pnpm-workspace.yaml": "pnpm-workspace", "requirements.txt": "pip", "pyproject.toml": "python-project",
    "Pipfile": "pipenv", "poetry.lock": "poetry-lock", "setup.py": "setuptools", "setup.cfg": "setuptools",
    "go.mod": "go-modules", "go.work": "go-workspace", "Cargo.toml": "cargo", "pom.xml": "maven",
    "build.gradle": "gradle", "build.gradle.kts": "gradle", "settings.gradle": "gradle", "Gemfile": "bundler",
    "composer.json": "composer", "mix.exs": "mix", "pubspec.yaml": "pub", "Makefile": "make", "justfile": "just",
    "nx.json": "nx", "turbo.json": "turborepo", "lerna.json": "lerna", "WORKSPACE": "bazel", "MODULE.bazel": "bazel",
    "uv.lock": "uv-lock", "environment.yml": "conda",
}
ENTRY_NAMES = {"main.py", "app.py", "wsgi.py", "asgi.py", "manage.py", "server.py", "__main__.py", "main.go",
               "index.js", "index.ts", "server.js", "server.ts", "app.js", "app.ts", "main.ts", "main.js", "Program.cs",
               "main.rs", "Main.java", "Application.java", "Procfile", "main.kt"}
SIGNAL_FILES = {
    "docker": lambda n: n == "Dockerfile" or n.startswith("Dockerfile.") or n.endswith(".Dockerfile") or n == "Containerfile",
    "compose": lambda n: re.fullmatch(r"(docker-)?compose(\.[\w.-]+)?\.ya?ml", n) is not None,
    "dockerignore": lambda n: n == ".dockerignore",
    "helm": lambda n: n == "Chart.yaml",
    "kustomize": lambda n: n in ("kustomization.yaml", "kustomization.yml"),
    "gitlab-ci": lambda n: n == ".gitlab-ci.yml",
    "jenkins": lambda n: n == "Jenkinsfile",
    "circleci": lambda n: False, "terraform": lambda n: n.endswith(".tf"),
    "ansible": lambda n: n in ("ansible.cfg", "playbook.yml"),
    "pulumi": lambda n: n.startswith("Pulumi.") and n.endswith(".yaml"),
    "openapi": lambda n: re.fullmatch(r"(openapi|swagger)[\w.-]*\.(ya?ml|json)", n) is not None,
    "protobuf": lambda n: n.endswith(".proto"), "graphql": lambda n: n.endswith((".graphql", ".gql")),
    "dvc": lambda n: n in ("dvc.yaml", "dvc.lock"), "mlflow": lambda n: n in ("MLproject", "mlflow.yaml"),
    "prometheus": lambda n: n.startswith("prometheus") and n.endswith((".yml", ".yaml")),
}
PATH_SIGNALS = {"github-actions": ".github/workflows/", "circleci": ".circleci/", "azure-pipelines": "azure-pipelines",
                "migrations": "migrations/", "alembic": "alembic/", "grafana": "grafana/", "helm-templates": "/templates/"}
K8S_KINDS = re.compile(r"^kind:\s*(Deployment|StatefulSet|DaemonSet|Job|CronJob|Service|Ingress|HTTPRoute|ConfigMap|Secret|"
                       r"PersistentVolumeClaim|PersistentVolume|StorageClass|ServiceAccount|Role|ClusterRole|RoleBinding|"
                       r"ClusterRoleBinding|NetworkPolicy|HorizontalPodAutoscaler|Namespace|CustomResourceDefinition)\s*$", re.M)
DEP_SIGNALS = {  # keyword -> (category, label); matched in manifests/imports (word-ish)
    "fastapi": ("web", "FastAPI"), "flask": ("web", "Flask"), "django": ("web", "Django"), "express": ("web", "Express"),
    "nestjs": ("web", "NestJS"), "@nestjs/core": ("web", "NestJS"), "next": ("web", "Next.js"), "react": ("web", "React"),
    "vue": ("web", "Vue"), "spring-boot": ("web", "Spring Boot"), "gin-gonic": ("web", "Gin"), "actix-web": ("web", "Actix"),
    "rails": ("web", "Rails"), "laravel": ("web", "Laravel"),
    "sqlalchemy": ("db", "SQLAlchemy"), "psycopg": ("db", "PostgreSQL driver"), "pymongo": ("db", "MongoDB"),
    "mysql": ("db", "MySQL"), "redis": ("cache", "Redis"), "pgvector": ("vector-db", "pgvector"), "prisma": ("db", "Prisma"),
    "celery": ("queue", "Celery"), "kafka": ("queue", "Kafka"), "pika": ("queue", "RabbitMQ"), "amqp": ("queue", "AMQP"),
    "openai": ("ai", "OpenAI SDK"), "anthropic": ("ai", "Anthropic SDK"), "langchain": ("ai", "LangChain"),
    "llama-index": ("ai", "LlamaIndex"), "llama_index": ("ai", "LlamaIndex"), "litellm": ("ai", "LiteLLM"),
    "vllm": ("ai", "vLLM"), "transformers": ("ai", "HF Transformers"), "sentence-transformers": ("ai", "Embeddings"),
    "qdrant": ("vector-db", "Qdrant"), "weaviate": ("vector-db", "Weaviate"), "chromadb": ("vector-db", "Chroma"),
    "pinecone": ("vector-db", "Pinecone"), "faiss": ("vector-db", "FAISS"), "milvus": ("vector-db", "Milvus"),
    "mlflow": ("ml", "MLflow"), "torch": ("ml", "PyTorch"), "tensorflow": ("ml", "TensorFlow"), "scikit-learn": ("ml", "scikit-learn"),
    "wandb": ("ml", "Weights & Biases"), "kubeflow": ("ml", "Kubeflow"), "airflow": ("ml", "Airflow"), "dvc": ("ml", "DVC"),
    "prometheus": ("observability", "Prometheus"), "opentelemetry": ("observability", "OpenTelemetry"),
    "sentry": ("observability", "Sentry"), "structlog": ("observability", "structlog"),
}
ENV_PATTERNS = [re.compile(p) for p in (
    r"os\.environ(?:\.get)?\s*[\[(]\s*['\"]([A-Z][A-Z0-9_]{2,})['\"]", r"os\.getenv\(\s*['\"]([A-Z][A-Z0-9_]{2,})['\"]",
    r"process\.env\.([A-Z][A-Z0-9_]{2,})", r"process\.env\[['\"]([A-Z][A-Z0-9_]{2,})['\"]\]",
    r"os\.Getenv\(\s*\"([A-Z][A-Z0-9_]{2,})\"", r"System\.getenv\(\s*\"([A-Z][A-Z0-9_]{2,})\"",
    r"\$\{([A-Z][A-Z0-9_]{2,})(?::?[-?+][^}]*)?\}", r"std::env::var\(\s*\"([A-Z][A-Z0-9_]{2,})\"",
    r"ENV\[['\"]([A-Z][A-Z0-9_]{2,})['\"]\]",
)]
ENV_FILE = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{2,})\s*=", re.M)
SECRET_NAME = re.compile(r"(^|[._-])(id_rsa|id_ed25519|credentials|secrets?)([._-]|$)|\.(pem|key|p12|pfx|jks|keystore)$|^\.env(\.|$)|^\.npmrc$|^\.pypirc$|^\.netrc$", re.I)
SECRET_CONTENT = [("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
                  ("aws-access-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
                  ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
                  ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
                  ("generic-assignment", re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*['\"][^'\"\s]{8,}['\"]"))]
TEXT_EXT = set(LANG) | {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".env", ".txt", ".md", ".xml", ".gradle", ".properties", ".conf", ".tfvars", ".hcl"}


def is_text_candidate(name):
    ext = os.path.splitext(name)[1].lower()
    return ext in TEXT_EXT or name in MANIFESTS or name.startswith((".env", "Dockerfile", "Jenkinsfile", "Procfile")) or name.startswith(("docker-compose", "compose"))


def read_text(path, limit):
    try:
        with open(path, "rb") as f:
            data = f.read(limit)
        if b"\0" in data:
            return None
        return data.decode("utf-8", "replace")
    except OSError:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root"); ap.add_argument("--output"); ap.add_argument("--markdown")
    ap.add_argument("--max-depth", type=int, default=12); ap.add_argument("--max-file-bytes", type=int, default=400_000)
    ap.add_argument("--extra-exclude", action="append", default=[], help="additional directory names to exclude")
    a = ap.parse_args()
    root = os.path.realpath(a.root)
    if not os.path.isdir(root):
        sys.exit(f"error: not a directory: {a.root}")
    excl = dict(EXCLUDE_DIRS); excl.update({d: "user-excluded" for d in a.extra_exclude})

    lang_files, lang_lines = Counter(), Counter()
    manifests, entries, signals, secrets_locs = [], [], defaultdict(list), []
    env_vars = defaultdict(set); deps = defaultdict(set); excluded, skipped = [], []
    generated, k8s_files, top_dirs, nfiles = [], [], Counter(), 0
    dep_texts = []

    for dp, dns, fns in os.walk(root, followlinks=False):
        rel_dir = os.path.relpath(dp, root); rel_dir = "" if rel_dir == "." else rel_dir
        depth = rel_dir.count(os.sep) + (1 if rel_dir else 0)
        keep = []
        for d in sorted(dns):
            full = os.path.join(dp, d); rel = os.path.join(rel_dir, d)
            if os.path.islink(full):
                skipped.append({"path": rel, "reason": "symlink not followed"}); continue
            if d in excl:
                excluded.append({"path": rel, "reason": excl[d]}); continue
            if depth >= a.max_depth:
                skipped.append({"path": rel, "reason": f"max depth {a.max_depth}"}); continue
            keep.append(d)
        dns[:] = keep
        for fn in sorted(fns):
            full = os.path.join(dp, fn); rel = os.path.join(rel_dir, fn)
            if os.path.islink(full):
                continue
            nfiles += 1
            top_dirs[rel.split(os.sep)[0] if os.sep in rel else "(root)"] += 1
            ext = os.path.splitext(fn)[1].lower()
            if any(h in fn for h in GENERATED_HINTS):
                generated.append(rel); continue
            if ext in LANG:
                lang_files[LANG[ext]] += 1
            if fn in MANIFESTS:
                manifests.append({"path": rel, "type": MANIFESTS[fn]})
            if fn in ENTRY_NAMES:
                entries.append(rel)
            for sig, fnc in SIGNAL_FILES.items():
                if fnc(fn):
                    signals[sig].append(rel)
            relp = rel.replace(os.sep, "/")
            for sig, frag in PATH_SIGNALS.items():
                if frag in "/" + relp and (ext in (".yml", ".yaml", ".sql", ".py", ".json") or sig == "azure-pipelines"):
                    signals[sig].append(rel)
            if SECRET_NAME.search(fn):
                secrets_locs.append({"path": rel, "kind": "secret-bearing filename pattern"})
            if not is_text_candidate(fn):
                continue
            try:
                size = os.path.getsize(full)
            except OSError:
                continue
            if size > a.max_file_bytes:
                skipped.append({"path": rel, "reason": f"larger than {a.max_file_bytes} bytes (content not scanned)"}); continue
            txt = read_text(full, a.max_file_bytes)
            if txt is None:
                continue
            if ext in LANG:
                lang_lines[LANG[ext]] += txt.count("\n") + 1
            if ext in (".yaml", ".yml") and K8S_KINDS.search(txt) and re.search(r"^apiVersion:", txt, re.M):
                k8s_files.append(rel)
            if fn.startswith(".env") or ext in (".env",):
                for m in ENV_FILE.finditer(txt):
                    env_vars[m.group(1)].add(rel)
            else:
                for pat in ENV_PATTERNS:
                    for m in pat.finditer(txt):
                        env_vars[m.group(1)].add(rel)
            for kind, pat in SECRET_CONTENT:
                if pat.search(txt):
                    secrets_locs.append({"path": rel, "kind": kind})
            if fn in MANIFESTS or ext in (".py", ".js", ".ts", ".tsx", ".go", ".java", ".kt", ".rs", ".rb") or fn.endswith((".yml", ".yaml")):
                low = txt.lower()
                for kw, (cat, label) in DEP_SIGNALS.items():
                    if re.search(r"(?<![\w-])" + re.escape(kw) + r"(?![\w])", low):
                        deps[(cat, label)].add(rel)

    if k8s_files:
        signals["kubernetes"] = k8s_files
    dedup = {}
    for s in secrets_locs:
        dedup[(s["path"], s["kind"])] = s
    inv = {
        "root": root, "file_count": nfiles,
        "languages": [{"language": l, "files": lang_files[l], "lines": lang_lines.get(l, 0)} for l, _ in lang_files.most_common()],
        "top_level_dirs": [{"dir": d, "files": c} for d, c in sorted(top_dirs.items())],
        "manifests": sorted(manifests, key=lambda m: m["path"]),
        "entry_point_candidates": sorted(entries),
        "signals": {k: sorted(set(v))[:50] for k, v in sorted(signals.items())},
        "dependency_signals": [{"category": c, "technology": l, "files": sorted(f)[:8], "weak_signal_note": "keyword match only; verify real usage in code"}
                               for (c, l), f in sorted(deps.items())],
        "env_var_names": [{"name": n, "files": sorted(f)[:5]} for n, f in sorted(env_vars.items())],
        "secret_bearing_locations": sorted(dedup.values(), key=lambda s: (s["path"], s["kind"])),
        "generated_files_skipped": sorted(generated)[:200],
        "excluded_paths": sorted(excluded, key=lambda e: e["path"]),
        "skipped_paths": sorted(skipped, key=lambda e: e["path"])[:300],
        "notes": ["Signals are leads, not proof; confirm by reading code.",
                  "Secret values are never reported; only locations/kinds.",
                  "Env var names are by static pattern; dynamic names are missed."],
    }
    if a.output:
        os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
        with open(a.output, "w") as f:
            json.dump(inv, f, indent=2, sort_keys=True)
    md = render_md(inv)
    if a.markdown:
        os.makedirs(os.path.dirname(os.path.abspath(a.markdown)), exist_ok=True)
        with open(a.markdown, "w") as f:
            f.write(md)
    if not a.output and not a.markdown:
        print(md)
    else:
        print(f"inventory: {nfiles} files, {len(inv['languages'])} languages, {len(inv['excluded_paths'])} excluded dirs")


def render_md(inv):
    L = ["# Repository Inventory (Argus)", "", f"Root: `{inv['root']}` · files scanned: {inv['file_count']}", "", "## Languages", "| Language | Files | Lines |", "|---|---|---|"]
    L += [f"| {x['language']} | {x['files']} | {x['lines']} |" for x in inv["languages"]]
    L += ["", "## Top-level directories", "| Dir | Files |", "|---|---|"] + [f"| `{x['dir']}` | {x['files']} |" for x in inv["top_level_dirs"]]
    L += ["", "## Manifests", "| Path | Type |", "|---|---|"] + [f"| `{m['path']}` | {m['type']} |" for m in inv["manifests"]]
    L += ["", "## Entry point candidates"] + [f"- `{e}`" for e in inv["entry_point_candidates"]]
    L += ["", "## Infrastructure signals"] + [f"- **{k}**: " + ", ".join(f"`{p}`" for p in v[:8]) + (" …" if len(v) > 8 else "") for k, v in inv["signals"].items()]
    L += ["", "## Technology keyword signals (weak; verify)", "| Category | Technology | Example files |", "|---|---|---|"]
    L += [f"| {d['category']} | {d['technology']} | " + ", ".join(f"`{f}`" for f in d["files"][:3]) + " |" for d in inv["dependency_signals"]]
    L += ["", "## Environment variable names (no values)", "| Name | Example files |", "|---|---|"]
    L += [f"| `{e['name']}` | " + ", ".join(f"`{f}`" for f in e["files"][:3]) + " |" for e in inv["env_var_names"]]
    L += ["", "## Secret-bearing locations (values never shown)", "| Path | Kind |", "|---|---|"] + [f"| `{s['path']}` | {s['kind']} |" for s in inv["secret_bearing_locations"]]
    L += ["", "## Excluded paths", "| Path | Reason |", "|---|---|"] + [f"| `{e['path']}` | {e['reason']} |" for e in inv["excluded_paths"]]
    if inv["skipped_paths"]:
        L += ["", "## Skipped (limits)", "| Path | Reason |", "|---|---|"] + [f"| `{e['path']}` | {e['reason']} |" for e in inv["skipped_paths"]]
    L += ["", "## Notes"] + [f"- {n}" for n in inv["notes"]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
