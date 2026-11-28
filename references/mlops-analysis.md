# MLOps & Model Lifecycle Analysis

Activate only on evidence of ML lifecycle code/config. A dependency (`torch`, `mlflow`) alone does NOT prove a model is trained, registered, or deployed.

## Detect
Training scripts/notebooks, configs (Hydra/YAML), DVC/lakeFS/Delta/Iceberg, orchestrators (Airflow, Prefect, Dagster, Kubeflow, Argo, Metaflow, SageMaker/Vertex pipelines), experiment trackers (MLflow, W&B, Neptune, TensorBoard), registries, feature stores (Feast, Tecton), serving (KServe, Seldon, BentoML, Triton, TorchServe, MLflow serving), monitoring (Evidently, Whylogs, Prometheus metrics for models).

## Analyze
Datasets (source, versioning, size if declared), ingestion, preprocessing, feature engineering, splits/leakage controls, training (framework, hyperparameters source, distributed/GPU config), experiment tracking (what is logged, where), evaluation (metrics, thresholds, gates), registry & versioning (stages/aliases), promotion workflow (manual/auto, who/what approves), deployment (target, rollout, canary/shadow), serving, monitoring (latency, drift, quality), retraining triggers, rollback.

## Separate infrastructures
| | Training | Inference |
Compute/GPU, scheduler, storage, scaling, networking, owners — as **declared**.

## Diagrams
ML lifecycle; training pipeline; experiment tracking architecture; model promotion workflow; model serving architecture; GPU infrastructure.

## Assessment checks
Unversioned data/models; no reproducibility (seeds, env pinning); no eval gate before promotion; training/serving skew; no drift monitoring; no rollback path; manual promotion without audit; model artifacts in git; GPU requests without limits/quotas.
