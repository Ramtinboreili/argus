#!/usr/bin/env python3
"""Argus documentation validator (stdlib, read-only).

Checks docs/architecture: README index coverage, internal links/anchors,
backticked repo path references exist, unfilled template placeholders,
empty documents, duplicate finding IDs, secret-like content, diagram<->doc
consistency, unlabeled-evidence heuristics.

Usage: validate-documentation.py DOCS_DIR [--repo-root DIR] [--json]
Exit: 0 ok (warnings allowed), 1 errors found.
"""
import argparse, json, os, re, sys
from collections import defaultdict

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
CODE_PATH = re.compile(r"`((?:\.{0,2}/)?[\w.@-]+(?:/[\w.@+-]+)+(?:\.[A-Za-z0-9]+)?)(?::(\d+)(?:-(\d+))?)?(?:#[\w.:]+)?`")
FENCE = re.compile(r"^```.*?^```", re.M | re.S)
FINDING = re.compile(r"^#{2,4}\s+(ARG-[A-Z0-9]+-\d{3})\b", re.M)
SECRETS = [("private key block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), ("AWS access key id", r"\bAKIA[0-9A-Z]{16}\b"),
           ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
           ("JWT", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
           ("credential assignment", r"(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*['\"]?(?!<redacted>|\*{3,}|<|\$\{|xxx|changeme|example)[A-Za-z0-9/+_\-]{12,}['\"]?"),
           ("URL with embedded credentials", r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@<>$]{4,}@")]
PLACEHOLDER = re.compile(r"<(YYYY-MM-DD|sha[^>]*|scope|name|CAT|Title|NNN|[^>]*\bor\b[^>]*)>|<!-- Fill from")
LABELS = re.compile(r"\*\*(Verified|Inferred|Unknown|Recommended)\*\*|\b(Verified|Inferred|Unknown|Recommended)\b")


def slug(h):
    s = re.sub(r"[^\w\s-]", "", h.strip().lower()); return re.sub(r"\s", "-", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("docs"); ap.add_argument("--repo-root", default=None); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    docs = os.path.realpath(a.docs)
    if not os.path.isdir(docs): sys.exit(f"error: not a directory: {a.docs}")
    repo = os.path.realpath(a.repo_root) if a.repo_root else None
    errors, warns = [], []
    E = lambda f, l, m: errors.append({"file": f, "line": l, "message": m})
    W = lambda f, l, m: warns.append({"file": f, "line": l, "message": m})

    mds, mmds = [], []
    for dp, dns, fns in os.walk(docs):
        dns[:] = sorted(d for d in dns if not d.startswith("."))
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            (mds if fn.endswith(".md") and fn != "ARCHITECTURE-FULL.md" else mmds if fn.endswith(".mmd") else []).append(p)
    rel = lambda p: os.path.relpath(p, docs)
    if not os.path.isfile(os.path.join(docs, "README.md")):
        E("README.md", 0, "missing documentation index README.md")
    if not mds: E(".", 0, "no markdown documents found")

    texts = {}
    for p in mds:
        try: texts[p] = open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError) as e: E(rel(p), 0, f"unreadable: {e}")

    headings = {}
    for p, t in texts.items():
        body = FENCE.sub("", t)
        headings[p] = {slug(m.group(1)) for m in re.finditer(r"^#{1,6}\s+(.+?)\s*#*$", body, re.M)}

    linked = set(); finding_ids = defaultdict(list)
    for p, t in texts.items():
        r = rel(p); no_code = FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), t)
        if len(re.sub(r"\s+", "", re.sub(r"^#.*$|^>.*$", "", no_code, flags=re.M))) < 80 and os.path.basename(p) != "README.md":
            W(r, 0, "document is nearly empty (no empty docs for absent technologies)")
        if t.rstrip().splitlines()[-1:] != ["<sub>#made with Argus</sub>"]:
            W(r, 0, "missing final footer line '<sub>#made with Argus</sub>'")
        for m in PLACEHOLDER.finditer(t):
            E(r, t.count("\n", 0, m.start()) + 1, f"unfilled template placeholder: {m.group(0)[:40]}")
        for m in LINK.finditer(no_code):
            tgt = m.group(1); ln = no_code.count("\n", 0, m.start()) + 1
            if re.match(r"^[a-z][a-z0-9+.-]*:", tgt, re.I) or tgt.startswith("mailto:"): continue
            path, _, anchor = tgt.partition("#")
            dest = p if not path else os.path.normpath(os.path.join(os.path.dirname(p), path))
            if path and not os.path.exists(dest):
                E(r, ln, f"broken internal link: {tgt}"); continue
            if path: linked.add(os.path.realpath(dest))
            if anchor and dest in headings and slug(anchor) not in headings[dest] and dest.endswith(".md"):
                W(r, ln, f"anchor not found: {tgt}")
        if repo:
            seen = set()
            for m in CODE_PATH.finditer(no_code):
                pth = m.group(1)
                if pth in seen or re.match(r"^(https?:|[a-z]+://)", pth) or pth.startswith("docs/architecture"): continue
                seen.add(pth); ln = no_code.count("\n", 0, m.start()) + 1
                if "*" in pth or "<" in pth: continue
                cand = os.path.normpath(os.path.join(repo, pth.lstrip("./") if pth.startswith("./") else pth))
                if not os.path.realpath(cand).startswith(repo): continue
                if not os.path.exists(cand):
                    # only flag if it looks like a real file path (has extension) to limit false positives
                    if re.search(r"\.[A-Za-z0-9]{1,8}$", pth): E(r, ln, f"referenced path does not exist in repo: {pth}")
                elif m.group(2) and os.path.isfile(cand):
                    try: n = sum(1 for _ in open(cand, "rb"))
                    except OSError: n = None
                    if n is not None and int(m.group(2)) > n: E(r, ln, f"line reference beyond end of file ({pth}:{m.group(2)}, file has {n} lines)")
        for m in SECRETS:
            for hit in re.finditer(m[1], t):
                E(r, t.count("\n", 0, hit.start()) + 1, f"possible sensitive value in docs ({m[0]}); redact it")
        for m in FINDING.finditer(t): finding_ids[m.group(1)].append((r, t.count("\n", 0, m.start()) + 1))
        if re.search(r"\b(is|are) (currently )?(running|healthy|deployed|live)\b", no_code, re.I) and re.search(r"kubernetes|k8s|manifest", t, re.I):
            W(r, 0, "claims runtime state ('running/healthy/deployed'); manifests only prove declared config")
        if re.search(r"\b(architecture|component|service|deploy)", t, re.I) and not LABELS.search(t) and os.path.basename(p) != "README.md":
            W(r, 0, "no evidence labels (Verified/Inferred/Unknown/Recommended) found")
        if "```mermaid" in t and not re.search(r"(?i)evidence|source", t):
            W(r, 0, "contains diagrams but no Evidence/Sources section")

    for fid, locs in finding_ids.items():
        if len(locs) > 1: E(locs[1][0], locs[1][1], f"duplicate finding ID {fid} (also at {locs[0][0]}:{locs[0][1]})")

    readme = os.path.join(docs, "README.md")
    if readme in texts:
        for p in mds:
            if p != readme and os.path.realpath(p) not in linked_from(texts[readme], readme):
                W(rel(p), 0, "not linked from README.md index")

    # diagram <-> docs consistency
    mmd_text = {p: open(p, encoding="utf-8", errors="replace").read() for p in mmds}
    all_md = "\n".join(texts.values())
    for p, t in mmd_text.items():
        if os.path.basename(p) not in all_md and rel(p) not in all_md:
            W(rel(p), 0, "diagram file not referenced by any document")
        core = "\n".join(l.strip() for l in t.splitlines() if l.strip() and not l.strip().startswith("%%"))
        if core and core not in "\n".join(l.strip() for l in all_md.splitlines()):
            W(rel(p), 0, "diagram content not mirrored verbatim in any document (docs may be stale or differ)")

    res = {"documents": len(mds), "diagram_files": len(mmds), "errors": errors, "warnings": warns,
           "not_performed": [] if repo else ["source path existence checks (--repo-root not given)"]}
    if a.json: print(json.dumps(res, indent=2))
    else:
        print(f"Documents: {len(mds)} · diagram files: {len(mmds)} · errors: {len(errors)} · warnings: {len(warns)}")
        for e in errors: print(f"ERROR   {e['file']}:{e['line']}: {e['message']}")
        for w in warns: print(f"WARN    {w['file']}:{w['line']}: {w['message']}")
        for n in res["not_performed"]: print(f"SKIPPED {n}")
    sys.exit(1 if errors else 0)


def linked_from(text, path):
    out = set()
    for m in LINK.finditer(FENCE.sub("", text)):
        t = m.group(1).split("#")[0]
        if t and not re.match(r"^[a-z][a-z0-9+.-]*:", t, re.I):
            out.add(os.path.realpath(os.path.normpath(os.path.join(os.path.dirname(path), t))))
    return out


if __name__ == "__main__":
    main()
