# Local background work

The Windows-compatible scheduler is a lightweight Python process; no cloud, Redis,
Windows task installation or SMTP is required. It is prepared but has not been run
against the existing development database. Review MIGRATION_PLAN.md first.

Create an ignored `research-artifacts/local-scheduler.json`:

```json
{
  "user_id": "YOUR_SMARTSTOCK_USER_UUID",
  "symbols": ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN"],
  "artifact_directory": "D:/SmartStock/research-artifacts/local-runtime",
  "jobs": ["market_ingestion", "news_sync", "alert_evaluation", "model_evaluation"]
}
```

From backend run `python -m scripts.local_scheduler --config ../research-artifacts/local-scheduler.json`.
The default only prints a plan and never opens the application database. After
database approval, add `--execute` to run or `--execute --once` for one bounded sweep.
Ctrl+C stops the process. If later launched with PowerShell Start-Process, use
`-WindowStyle Hidden`, preserve its PID, and redirect logs to ignored local files.

Jobs run every 5 minutes (market observations),8hours (news),1minute (alerts), and
1day (candidate model evaluation). The provider request budget is a separate local
SQLite file with a cross-process atomic25-request/day cap for Marketaux. Three
articles/request and one-hour cache preserve the published free quota. Other manual
validation calls also consume account quota and should not be repeated needlessly.
Provider429s are respected without a retry storm.

Atomic SQLite claims prevent another scheduler from executing the same job/time
slot. Claims have bounded leases; job execution is limited to260seconds; candidate
subprocesses are killed after240seconds. Failures retry at most3times with backoff;
successful slots are never replayed. Execution rows retain state, attempt count,
timestamps and sanitized result/error classes. No HTTP URL, credential or exception
payload is logged. A restarted process may retry an interrupted slot; jobs use
existing article URL/event deduplication and atomic cache-file replacement.

Market ingestion writes labelled observations to an ignored local cache file.
Upstox-unconfigured rows remain unavailable. News/alert jobs run only for the
configured active owner and preserve source/publication/entity identity. Email
delivery is always disabled. Market hours/holiday behavior is provider data, never
invented by the scheduler.

Model evaluation stays UNCONFIGURED until a trusted `model_dataset` path is supplied
in the config. It must contain authorized nonfixture adjusted data, confirmed model
development rights and source evidence. FMP personal-use data is prohibited for
this purpose. Candidate reports go into a separate directory and are never promoted
automatically. A scheduled training/evaluation run is not a production prediction.
