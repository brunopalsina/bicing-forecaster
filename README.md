# Bicing availability forecaster

> Result: MAE vs best baseline — _to be filled_ (no model trained yet; collection ongoing)

## Architecture

Data collection is handled outside GitHub Actions: an AWS Lambda (`bicing-collector`) runs every 10 minutes via Amazon EventBridge Scheduler (project region `eu-north-1`) and writes station observations to Supabase Postgres. GitHub Actions keeps only a manual `workflow_dispatch` trigger for debugging.

Local analysis reads the same Postgres table through `src/data_quality.py`; diagnostic plots are written to gitignored `data/`.

## Modeling

Not started yet. Plan: baselines first, then a global LightGBM model with time-based validation and MLflow tracking. Cyclic time features are under investigation in `src/data_quality.py`; see `docs/decisions.md`.

## Deployment

Planned: FastAPI in Docker, deployed to AWS ECR + App Runner after a model beats the baselines.

## Next steps

- Finish 3–4 weeks of clean collection.
- Test Open-Meteo weather fetch, then backfill hourly weather for the collected period.
- Rerun data-quality/cyclic diagnostics with more data before fixing the final feature set.
- Train baselines + LightGBM in MLflow, then containerize and deploy the API.
