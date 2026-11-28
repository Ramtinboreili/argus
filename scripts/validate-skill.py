#!/usr/bin/env python3
"""Validate the Argus skill itself: SKILL.md frontmatter, required references/templates/scripts,
and that every references/templates path mentioned in SKILL.md exists. Usage: validate-skill.py [SKILL_DIR]"""
import os, re, sys
d = os.path.realpath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), ".."))
errs = []
sk = os.path.join(d, "SKILL.md")
if not os.path.isfile(sk): sys.exit("SKILL.md missing")
t = open(sk, encoding="utf-8").read()
m = re.match(r"---\n(.*?)\n---\n", t, re.S)
if not m: errs.append("missing YAML frontmatter")
else:
    fm = dict(re.findall(r"^(\w[\w-]*):\s*(.+)$", m.group(1), re.M))
    if not re.fullmatch(r"[a-z0-9-]{1,64}", fm.get("name", "")): errs.append("invalid/missing name")
    if not 20 < len(fm.get("description", "")) <= 1024: errs.append("description missing or >1024 chars")
req = {"references": "repository-analysis software-architecture docker-analysis kubernetes-analysis cicd-analysis ai-architecture mlops-analysis database-networking observability-security engineering-assessment documentation-standards".split(),
       "templates": "repository-overview software-architecture docker-deployment kubernetes-deployment cicd-architecture ai-architecture mlops-architecture infrastructure engineering-review final-report".split()}
for sub, names in req.items():
    for n in names:
        if not os.path.isfile(os.path.join(d, sub, n + ".md")): errs.append(f"missing {sub}/{n}.md")
for s in ("repository-inventory", "validate-diagrams", "validate-documentation", "validate-skill", "build-single-document", "export-document"):
    if not os.path.isfile(os.path.join(d, "scripts", s + ".py")): errs.append(f"missing scripts/{s}.py")
for ref in set(re.findall(r"`((?:references|templates|scripts)/[\w.-]+)`", t)):
    if not os.path.exists(os.path.join(d, ref)): errs.append(f"SKILL.md references missing {ref}")
lines = t.count("\n")
print(f"SKILL.md lines: {lines}" + (" (consider trimming; >500)" if lines > 500 else ""))
print("\n".join("ERROR " + e for e in errs) or "skill structure OK")
sys.exit(1 if errs else 0)
