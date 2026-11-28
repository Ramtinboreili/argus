#!/usr/bin/env python3
"""Argus Mermaid validator (stdlib). Structural checks always; real syntax check
only if Mermaid CLI `mmdc` is already on PATH (never installed by this script).

Usage: validate-diagrams.py DOCS_DIR [--json] [--no-mmdc]
Exit: 0 ok (warnings allowed), 1 errors found.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

TYPES = ("flowchart", "graph", "sequenceDiagram", "classDiagram", "stateDiagram-v2", "stateDiagram", "erDiagram",
         "journey", "gantt", "pie", "gitGraph", "mindmap", "timeline", "C4Context", "C4Container", "C4Component",
         "C4Dynamic", "C4Deployment", "requirementDiagram", "quadrantChart", "sankey-beta", "xychart-beta",
         "block-beta", "architecture-beta", "packet-beta", "kanban")
FENCE = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
PAIRS = {"[": "]", "(": ")", "{": "}"}


def strip_frontmatter_and_comments(src):
    s = src.lstrip()
    if s.startswith("---"):
        end = s.find("\n---", 3)
        if end != -1:
            s = s[end + 4:]
    return "\n".join(l for l in s.splitlines() if not l.strip().startswith("%%")).strip()


def check(src):
    errs, warns = [], []
    body = strip_frontmatter_and_comments(src)
    if not body:
        return ["empty diagram"], warns, None
    # `%%{init}%%` directives are removed by the comment filter; fine.
    first = body.splitlines()[0].strip()
    dtype = next((t for t in TYPES if re.match(re.escape(t) + r"\b", first)), None)
    if not dtype:
        errs.append(f"unknown or missing diagram type on first line: {first[:40]!r}")
        return errs, warns, None
    lines = body.splitlines()
    if len(lines) < 2:
        errs.append("diagram has a type line but no content")
    # quotes balanced per line
    for i, l in enumerate(lines, 1):
        if l.count('"') % 2:
            errs.append(f"line {i}: unbalanced double quote")
    # bracket balance (outside quoted strings), whole diagram
    stack = []
    for i, l in enumerate(lines, 1):
        t = re.sub(r'"[^"]*"', '""', l)
        if dtype.startswith(("sequence", "erDiagram", "gantt", "pie", "journey")):
            continue
        for ch in t:
            if ch in PAIRS:
                stack.append((ch, i))
            elif ch in PAIRS.values():
                if not stack or PAIRS[stack[-1][0]] != ch:
                    errs.append(f"line {i}: unmatched {ch!r}"); stack = []; break
                stack.pop()
        if i and stack and False:
            pass
    for ch, i in stack[:1]:
        errs.append(f"line {i}: unclosed {ch!r}")
    # block balance
    openers = {"flowchart": r"^\s*subgraph\b", "graph": r"^\s*subgraph\b", "sequenceDiagram": r"^\s*(alt|opt|loop|par|critical|break|rect|box)\b",
               "stateDiagram-v2": r"^\s*state\s+.*\{\s*$", "stateDiagram": r"^\s*state\s+.*\{\s*$"}
    if dtype in openers:
        n_open = sum(1 for l in lines if re.match(openers[dtype], l))
        n_end = sum(1 for l in lines if re.match(r"^\s*end\s*$", l)) if "state" not in dtype else sum(1 for l in lines if l.strip() == "}")
        if n_open != n_end:
            errs.append(f"block mismatch: {n_open} opener(s) vs {n_end} closer(s)")
    if dtype in ("flowchart", "graph"):
        if not re.match(r"^(flowchart|graph)\s+(TB|TD|BT|RL|LR)\b", first):
            warns.append("flowchart without explicit direction (TB/TD/BT/RL/LR)")
        nodes = set(re.findall(r"(?m)^\s*([A-Za-z_][\w-]*)\s*(?:[\[({>]|-->|---|-\.|==|\s*&)", body))
        if len(nodes) > 30:
            warns.append(f"~{len(nodes)} nodes; consider splitting (standard: <=25)")
        if re.search(r"-->\s*$", body, re.M):
            errs.append("edge with missing target (line ends with -->)")
        if re.search(r"\bend\b(?=\s*[\]\)\}])", body):
            warns.append("label contains bare word 'end' (breaks Mermaid); quote or capitalize it")
    if dtype == "sequenceDiagram" and not re.search(r"(->>|-->>|->|-->|-x|--x|-\)|--\))", body):
        warns.append("sequence diagram has no messages")
    if dtype == "erDiagram" and not re.search(r"\|[|o{]|[|o}]\|", body) and "{" not in body:
        warns.append("ER diagram has no relationships or entities")
    return errs, warns, dtype


def run_mmdc(src, mmdc):
    with tempfile.TemporaryDirectory() as td:
        i, o = os.path.join(td, "d.mmd"), os.path.join(td, "d.svg")
        open(i, "w").write(src)
        try:
            r = subprocess.run([mmdc, "-i", i, "-o", o], capture_output=True, text=True, timeout=60)
        except (subprocess.TimeoutExpired, OSError) as e:
            return f"mmdc failed to run: {e}"
        return None if r.returncode == 0 else (r.stderr.strip().splitlines() or ["mmdc error"])[-1][:200]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("docs"); ap.add_argument("--json", action="store_true"); ap.add_argument("--no-mmdc", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(a.docs):
        sys.exit(f"error: not a directory: {a.docs}")
    mmdc = None if a.no_mmdc else shutil.which("mmdc")
    items = []
    for dp, dns, fns in os.walk(a.docs):
        dns[:] = sorted(d for d in dns if not d.startswith("."))
        for fn in sorted(fns):
            p = os.path.join(dp, fn); rel = os.path.relpath(p, a.docs)
            try:
                txt = open(p, encoding="utf-8").read()
            except (OSError, UnicodeDecodeError):
                continue
            if fn == "ARCHITECTURE-FULL.md":
                continue
            if fn.endswith(".mmd"):
                items.append((rel, 1, txt))
            elif fn.endswith(".md"):
                for m in FENCE.finditer(txt):
                    items.append((rel, txt.count("\n", 0, m.start()) + 2, m.group(1)))
    results, nerr, nwarn = [], 0, 0
    for rel, line, src in items:
        e, w, t = check(src)
        if mmdc and not e:
            r = run_mmdc(src, mmdc)
            if r: e.append("mmdc: " + r)
        nerr += len(e); nwarn += len(w)
        results.append({"file": rel, "line": line, "type": t, "errors": e, "warnings": w})
    summary = {"diagrams": len(items), "errors": nerr, "warnings": nwarn,
               "syntax_check": "mermaid-cli" if mmdc else "structural-only (mmdc not found on PATH; not installed by Argus)",
               "results": results}
    if a.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Diagrams checked: {len(items)} · errors: {nerr} · warnings: {nwarn}\nSyntax check: {summary['syntax_check']}")
        for r in results:
            for m in r["errors"]: print(f"ERROR   {r['file']}:{r['line']}: {m}")
            for m in r["warnings"]: print(f"WARN    {r['file']}:{r['line']}: {m}")
        if not items: print("NOTE    no Mermaid diagrams found")
    sys.exit(1 if nerr else 0)


if __name__ == "__main__":
    main()
