"""Your feature.

Edit this function to build your feature.
Use only the Python standard library and databricks-sdk - no new packages.

get_feature(ws, job_id) must return a dict:
    {
        "title": str,
        "description": str,
        "columns": [str, ...],
        "rows": [[...], ...],                                # one list per row, same order as columns
        "chart": None or [{"label": str, "value": float}, ...],  # optional bar chart
    }

ws     = a databricks.sdk WorkspaceClient, signed in as the app's service principal
job_id = the training job wired to this app (None in layer 1)
"""
from datetime import datetime, timezone
from itertools import islice


def get_feature(ws, job_id) -> dict:
    # Default example: the last 5 runs of the training job
    if not job_id:
        return {
            "title": "Last 5 training runs",
            "description": "No training job is wired to this app yet. Check out layer-2 and redeploy.",
            "columns": [],
            "rows": [],
            "chart": None,
        }
    try:
        runs = list(islice(ws.jobs.list_runs(job_id=int(job_id), limit=5), 5))
    except Exception as e:
        return {
            "title": "Last 5 training runs",
            "description": f"Could not read the job's runs: {e}",
            "columns": [],
            "rows": [],
            "chart": None,
        }

    rows, chart = [], []
    for r in runs:
        started = (
            datetime.fromtimestamp(r.start_time / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            if r.start_time
            else "-"
        )
        state = r.state.result_state.value if r.state and r.state.result_state else (
            r.state.life_cycle_state.value if r.state and r.state.life_cycle_state else "-"
        )
        duration_ms = r.run_duration or r.execution_duration or 0
        seconds = round(duration_ms / 1000, 1)
        rows.append([r.run_id, started, state, seconds])
        chart.append({"label": started[11:19], "value": seconds})

    return {
        "title": "Last 5 training runs",
        "description": "Run history of this app's training job. Click Train model, then Refresh."
        if runs
        else "No runs yet. Click Train model above, then Refresh.",
        "columns": ["Run ID", "Started", "Result", "Duration (s)"],
        "rows": rows,
        "chart": list(reversed(chart)) or None,  # oldest first
    }
