# Decisions

Format: `### Title` then one line each for **Context**, **Decision**, **Why**, **Consequences**.

### GitHub Actions cron instead of Airflow
- Context: need a scheduled collector with minimal infrastructure.
- Decision: use GitHub Actions cron.
- Why: free for public repos, no orchestrator to run or maintain.
- Consequences: cron can be delayed; no complex DAGs. Scheduling was later moved to AWS (see below).

### LightGBM global model
- Context: little per-station history at the start.
- Decision: train one global model across all stations.
- Why: shares patterns across stations; simpler to serve.
- Consequences: station identity must be a feature; per-station calibration can come later.

### Time-based validation
- Context: forecasting future availability.
- Decision: validate on later time blocks, never random splits.
- Why: random splits leak future information and overstate skill.
- Consequences: metrics reflect forward forecasting; need enough weeks of data.

### Postgres free tier for storage
- Context: need durable storage for scheduled collection.
- Decision: use a free Postgres tier.
- Why: SQL is familiar, cheap, and fits time-stamped observations.
- Consequences: limits on connections/retention; never commit `DATABASE_URL` (use env vars, GitHub Secrets or Lambda env vars).

### CityBikes v2 feed and 10-minute polling
- Context: need a first station-status source and polling cadence.
- Decision: use the CityBikes v2 `bicing` network endpoint; poll every 10 minutes.
- Why: no API key, 545 stations; revised from 15 minutes to get finer temporal resolution and more training points.
- Consequences: roughly 78k rows/day at 544–545 stations, so monitor free-tier storage and add retention if needed; delayed or missed scheduler runs create gaps; validate `+00:00Z` timestamps and use top-level `id` as station key.

### EventBridge Scheduler + Lambda instead of GitHub Actions cron
- Context: GitHub Actions fired ~3 of ~150 expected 10-minute runs in a day; cron syntax was valid and GitHub documents load-related delays/drops.
- Decision: run the collector as an AWS Lambda invoked by EventBridge Scheduler `rate(10 minutes)` in the project region `eu-north-1`; keep GitHub Actions `workflow_dispatch` only.
- Why: reliable timing and retries, Python code reused unchanged, and it builds the AWS skills already in the plan.
- Consequences: `DATABASE_URL` now lives in a Lambda environment variable; the deployment zip excludes `pandas`; new-experience accounts are locked to their assigned region, so Supabase Frankfurt is accessed cross-region.

### Open-Meteo weather backfill (no live weather collector)
- Context: weather likely affects Bicing demand; need historical weather aligned with collected station observations.
- Decision: use Open-Meteo (no API key) for Barcelona (`41.3874,2.1686`): hourly `temperature_2m`, `rain`, `wind_speed_10m`. Test with forecast API `past_days=5`; after Bicing collection stops, do a one-time archive backfill for the collected period.
- Why: free, simple HTTP API; historical archive covers training window; 1-2 months hourly for one location is tiny (~1.4k rows), so no scheduler needed.
- Consequences: archive has a few-day lag, so recent checks use forecast API; align timezone/hour granularity with Bicing `observed_at`; store raw weather vars and do feature engineering later in `features.py`.

### Data-quality checks before modeling
- Context: need to trust the 10-minute series before using it for time-based features.
- Decision: use a local read-only script (`src/data_quality.py`) with SQL/pandas for null/non-numeric checks, timestamp-null checks, interval distributions, and plots saved under gitignored `data/`.
- Why: the collector writes to Postgres, and a cheap diagnostic loop catches gaps or schema issues early without adding infrastructure.
- Consequences: local analysis needs `pandas`, `numpy`, `matplotlib`, `sqlalchemy` and `python-dotenv`; no plots are shown inline in WSL, so PNGs are opened with Windows tools.

### Cyclic time-of-day diagnostics
- Context: station availability appears to have a daily shape, but decimal-hour Pearson correlation is weak and station baselines differ.
- Decision: convert `observed_at` to Barcelona local time, encode hours as sin/cos harmonics k=1..4, compute averaged within-station correlation matrices, and report both raw and station-day-centered R² as diagnostics.
- Why: sinusoidal features preserve the 24h cycle, per-station matrices avoid confusing between-station differences with time effects, and station-day centering isolates daily shape from whole-day level shifts.
- Consequences: these features are computable at serving time, but ~4.8 days is too little to fix a final describing function; final inclusion must be validated on later time blocks after 3-4 weeks of collection.
