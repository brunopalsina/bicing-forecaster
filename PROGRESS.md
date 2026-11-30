# Progress

## Current state
- Project root: `bicing/`; local `main` at `4d8d205`; uncommitted `src/data_quality.py` and `requirements.txt` are ready for a PR.
- Python 3.14.4 venv at `../venv`; `.env` exists locally (gitignored) with `DATABASE_URL`.
- Phase 1 (collection) running: AWS Lambda `bicing-collector` + EventBridge `rate(10 minutes)` in `eu-north-1`, writing to Supabase Postgres (Frankfurt session pooler).
- Feed: CityBikes v2 `bicing`, 10-min cadence (see `docs/decisions.md`). DB truncated 2026-11-25; ~375k rows by 2026-11-30 (~4.8 days), with healthy 10-min intervals.
- Weather fetch script (`src/weather.py`) merged; weather backfill still pending.
- New local data-quality script checks nulls/non-numeric values, timestamp gaps, collection-interval distribution, averaged within-station cyclic correlations and raw/centered R²; plots go to gitignored `data/`.
- Next focus while Bicing data fills: keep collection clean, then rerun data-quality diagnostics before modeling.

## Done
- [x] Scaffold directories and empty `src/` placeholders
- [x] Local-only notes; tracked docs, ignores, Phase 1 requirements
- [x] `git init -b main`; commits `a0d69d6`, `25397a5`, `86e6dbe`, `fda5b63`
- [x] SSH auth configured; `main` pushed to GitHub
- [x] First nine PRs opened and merged
- [x] Bicing feed inspected; fields, station keys and cadence options identified
- [x] Align `requirements.txt` with psycopg v3 driver
- [x] Implement `src/collect.py`: fetch JSON, validate keys, parse timestamps, write via SQLAlchemy using `DATABASE_URL` from the environment
- [x] Configure free Postgres instance (Supabase); secrets only in env vars, GitHub Secrets or the Lambda env var
- [x] Diagnose GitHub Actions cron: valid YAML, but GitHub delays/drops most 10-minute runs
- [x] Add AWS Lambda collector + EventBridge Scheduler in `eu-north-1`; manual test returned `{"rows": 544}`
- [x] Remove GitHub Actions `schedule`; keep `workflow_dispatch` for manual runs
- [x] Wipe DB for a clean 10-minute time series
- [x] Add Open-Meteo weather fetch script and decision record
- [x] Build first local data-quality analysis in `src/data_quality.py` (uncommitted)

## To do
- [x] Delete stale `docs/neutral-progress` branch locally and on GitHub
- [x] Choose polling cadence (10 min) and record the decision
- [x] Add CityBikes v2 feed/cadence decision entry to `docs/decisions.md`
- [x] Verify whether PR #6 cron rewrite re-registers the schedule (it did not reliably)
- [x] Verify first scheduled Lambda batch in Postgres
- [x] Commit data-quality script + local-analysis dependencies via PR
- [ ] Continue 3-4 weeks of collection before modeling
- [ ] Test Open-Meteo last-5-days weather fetch script (forecast API, `past_days=5`)
- [ ] After Bicing collection stops, backfill 1-2 months hourly weather from Open-Meteo archive and join by hour
- [ ] Rerun cyclic/R² diagnostics with >=3 weeks of data before choosing final time features
- [ ] Later: baselines + LightGBM with time-based validation in MLflow, FastAPI/Docker, AWS ECR + App Runner

## Open problems
- `ruff` not installed; `ruff check src tests` cannot run yet
- No tests yet (`tests/` is empty)
- AWS CLI not installed; Lambda updates currently via console + rebuilt zip
- Lambda zip excludes `pandas`/`numpy`/`matplotlib`; local analysis deps are in `requirements.txt` only
- `.cache.sqlite` from the weather API cache is untracked; decide whether to ignore it
- Only ~4.8 days of data: too little to infer stable daily curves or weekday effects
- New AWS experience locks the project to `eu-north-1`; Supabase is in Frankfurt (acceptable latency)
