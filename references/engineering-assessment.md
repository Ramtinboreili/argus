# Engineering Assessment

Performed after documentation, using the same evidence. Acts as senior reviewer: architect, backend, DevOps, SRE, security, AI/MLOps (as applicable).

## Dimensions
Architecture quality; code organization; coupling/cohesion; performance bottlenecks (N+1, sync I/O in hot paths, unbounded queries); resource inefficiencies; deployment weaknesses; K8s misconfigurations; security risks; reliability; scalability; observability gaps; AI inference inefficiencies; MLOps gaps; tech debt (TODO/FIXME clusters, dead code, duplicated logic, outdated deps, missing tests).

## Finding record (required fields)
```
### ARG-<CAT>-<NNN>: <Title>
- Category: Architecture|Code|Performance|Deployment|Kubernetes|Security|Reliability|Scalability|Observability|AI|MLOps|Debt|Docs
- Classification: Confirmed issue | Potential risk | Improvement opportunity
- Severity: Critical|High|Medium|Low|Informational
- Confidence: High|Medium|Low
- Location: path:line (and symbol)
- Evidence: quoted/paraphrased minimal snippet (no secrets)
- Explanation:
- Potential impact:
- Recommendation: (Recommended — not existing behavior)
- Priority: P0|P1|P2|P3
```
IDs are stable: `CAT` ∈ ARCH, CODE, PERF, DEP, K8S, SEC, REL, SCAL, OBS, AI, MLOPS, DEBT, DOC. Reuse the same ID on re-runs for the same issue. Check duplicates before writing.

## Severity guide
- Critical: exploitable now / data loss / outage by default, High confidence.
- High: serious risk under realistic conditions.
- Medium: notable weakness, workaround exists.
- Low: minor / hygiene.
- Informational: observation.

## Rules
- Confirmed = reproducible by reading code/config alone. If it depends on runtime state you cannot see, it is a **Potential risk**.
- Severity must not exceed what evidence supports; low confidence caps at Medium unless user-impact is obvious.
- Each recommendation: concrete, minimal change, trade-off if any. Don't apply changes.
- Sort by priority; include a summary table at top and tech-debt register in `technical-debt.md`; roadmap in `recommendations.md` (quick wins / short / long term).
- Praise real strengths briefly ("Notable strengths") — evidence-based.
