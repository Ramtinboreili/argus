# Kubernetes Architecture Analysis

Activate only if manifests, Helm charts, Kustomize or operator CRs exist.

## Rendering
Prefer reading templates directly. Rendering (`helm template`, `kustomize build`) is **extra execution**: only if user authorizes and tool is installed (never install it). Otherwise document values/templates statically and state that rendered output was not verified.

## Resources to inventory
Namespace, Deployment, StatefulSet, DaemonSet, Job, CronJob, Pod, Service (type, ports, selectors), Ingress/Gateway/HTTPRoute (hosts, paths, TLS, class), ConfigMap, Secret (names/keys only), PV/PVC/StorageClass, ServiceAccount, Role/ClusterRole/Bindings, NetworkPolicy, HPA/VPA/PDB, ResourceQuota/LimitRange, CRDs/custom resources, operators.

## Per workload
Image(s) + tag policy; replicas; strategy; command/args; env (names, `valueFrom` sources); volumes/mounts; requests/limits (CPU, memory, `nvidia.com/gpu`); probes (readiness/liveness/startup — parameters); init containers; sidecars; securityContext (runAsNonRoot, readOnlyRootFilesystem, capabilities, privileged); nodeSelector, affinity/anti-affinity, tolerations, topologySpread; serviceAccount; priorityClass; terminationGracePeriod/preStop.

## Relationships to explain
Container → Pod → controller → Service (selector label match; verify matches!) → Ingress → external traffic; PVC → PV/StorageClass; ConfigMap/Secret → pod consumption; ServiceAccount → RBAC; NetworkPolicy → allowed paths.
Check label/selector/port-name mismatches and dangling references (Service with no matching pods, PVC with no StorageClass, Ingress backend missing).

## Helm / Kustomize
Chart name/version, dependencies, `values.yaml` defaults, per-env value files, templated toggles (what is optional), overlays/patches (what each environment changes).

## GPU scheduling (if present)
Resource names, device plugin/operator refs, node labels/taints, MIG/time-slicing configs, runtimeClass.

## Diagrams
1. Cluster architecture (namespaces, workloads, ingress, storage).
2. Namespace/workload topology.
3. Service communication.
4. Ingress/traffic routing.
5. Persistent storage.
6. Deployment dependency (init order, operators, CRDs).
7. GPU scheduling (if applicable).

## Evidence discipline
Three distinct labels in every K8s doc:
- **Declared** (manifest/chart says so),
- **Runtime-supplied** (user gave `kubectl` output etc. — cite it, with date),
- **Inferred/Recommended**.
Never write "is running/healthy/scaled to N" from manifests. Write "declares `replicas: 3`".
