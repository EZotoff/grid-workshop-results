# Grid workshop — results

Public record of the Agentic AI power-grid workshop (15 December 2026).
Written only by the publisher script; teams never push here.

- [`leaderboard.md`](leaderboard.md) — the current board, ranked by
  **worst-case score first**, refreshed every 15 minutes during the session.
- [`snapshots/`](snapshots/) — one JSON snapshot per publish: per-team rung,
  strategy, worst and mean, plus hint flags. Scores only — no per-scenario
  traces, no strategy text.
- [`debrief.md`](debrief.md) — after the event: aggregated predictions versus
  outcomes and lessons, operator-reviewed before publishing.

Update mechanism: `ops/publisher.py` (in this repo) reads the workshop
collector's `/state.json` with the instructor token, skips when the board is
unchanged, and commits one snapshot per change. A crash loses at most 15
minutes of snapshots; the live dashboard on the day remains the
collector's own page.
