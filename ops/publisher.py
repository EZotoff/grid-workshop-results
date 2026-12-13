"""Publish leaderboard snapshots from the collector to the results repo.

Reads `GET /state.json` (instructor token from the environment), writes
`leaderboard.md` plus a timestamped snapshot with score-level data only —
never per-scenario traces, never strategy text — and pushes when the board
changed. Runs from a clone of EZotoff/grid-workshop-results; skip-if-unchanged
keeps the commit count low.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

REPO_DIR = Path(os.environ.get("GRID_RESULTS_REPO", Path.home() / ".local/share/grid-workshop/results"))


def log(message: str) -> None:
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} publisher: {message}", flush=True)


def fetch_state() -> dict | None:
    base = os.environ.get("COLLECTOR_URL", "").rstrip("/")
    token = os.environ.get("COLLECTOR_INSTRUCTOR_TOKEN", "")
    if not base or not token:
        log("COLLECTOR_URL or COLLECTOR_INSTRUCTOR_TOKEN missing; skipping")
        return None
    request = urllib.request.Request(
        f"{base}/state.json", headers={"Authorization": f"Bearer {token}"}
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except (OSError, urllib.error.URLError, json.JSONDecodeError) as error:
        log(f"collector unreachable: {error}")
        return None


def leaderboard_md(results: list[dict], hints: list[dict]) -> str:
    hinted = {(h.get("team"), h.get("rung")) for h in hints}
    rows = sorted(results, key=lambda r: (r.get("worst", -1e9), r.get("mean", -1e9)), reverse=True)
    lines = [
        "# Grid workshop — live leaderboard",
        "",
        f"Snapshot: {datetime.now(UTC).isoformat(timespec='seconds')}",
        "",
        "Ranked by worst-case score first, then mean. A rung with a hint is not counted as mastery.",
        "",
        "| Rank | Team | Rung | Strategy | Worst | Mean |",
        "|---|---|---|---|---|---|",
    ]
    for rank, row in enumerate(rows, 1):
        flag = " *(hinted)*" if (row.get("team"), row.get("rung")) in hinted else ""
        lines.append(
            f"| {rank} | {row.get('team')} | {row.get('rung')}{flag} | "
            f"{row.get('strategy')} | {row.get('worst')} | {row.get('mean')} |"
        )
    if not rows:
        lines.append("| – | no results yet | | | | |")
    lines.append("")
    return "\n".join(lines)


def snapshot_payload(state: dict) -> dict:
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "results": [
            {k: row.get(k) for k in ("team", "rung", "strategy", "worst", "mean")}
            for row in state.get("results", [])
        ],
        "hints": [{"team": h.get("team"), "rung": h.get("rung")} for h in state.get("hints", [])],
        "announcements": len(state.get("announcements", [])),
    }


def git(repo: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=repo, check=True, capture_output=True, text=True)


def main() -> int:
    state = fetch_state()
    if state is None:
        return 0
    board = leaderboard_md(state.get("results", []), state.get("hints", []))
    board_path = REPO_DIR / "leaderboard.md"
    previous = board_path.read_text(encoding="utf-8") if board_path.exists() else ""
    if board == previous:
        log("board unchanged; skipping")
        return 0
    stamps = Path("snapshots")
    snapshot_dir = REPO_DIR / "snapshots"
    snapshot_dir.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    (snapshot_dir / f"{stamp}.json").write_text(
        json.dumps(snapshot_payload(state), indent=1, sort_keys=True), encoding="utf-8"
    )
    board_path.write_text(board, encoding="utf-8")
    git(REPO_DIR, "add", "leaderboard.md", f"snapshots/{stamp}.json")
    git(REPO_DIR, "-c", "user.name=EZotoff", "-c", "user.email=ezotoff@users.noreply.github.com",
        "commit", "-q", "-m", f"chore: leaderboard snapshot {stamp}")
    git(REPO_DIR, "push", "-q", "origin", "main")
    log(f"published snapshot {stamp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
