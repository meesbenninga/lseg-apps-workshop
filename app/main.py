"""LSEG Apps workshop backend.

Only uses packages that are preinstalled in the Databricks Apps runtime
(fastapi, uvicorn, databricks-sdk) -> no pip install at deploy time.
"""
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="LSEG Apps Workshop")

STATIC_DIR = Path(__file__).parent / "static"
JOB_ID = os.environ.get("TRAIN_JOB_ID")  # injected via valueFrom (layer 2)
TERMINAL_STATES = {"TERMINATED", "SKIPPED", "INTERNAL_ERROR"}

_ws = None


def ws():
    """Lazy WorkspaceClient. In Databricks Apps it authenticates as the app's
    service principal automatically; locally it uses DATABRICKS_CONFIG_PROFILE."""
    global _ws
    if _ws is None:
        from databricks.sdk import WorkspaceClient
        _ws = WorkspaceClient()
    return _ws


def _extract_run_id(waiter):
    for getter in (lambda: waiter.response.run_id, lambda: waiter.run_id):
        try:
            run_id = getter()
            if run_id:
                return run_id
        except Exception:
            pass
    raise HTTPException(status_code=500, detail="Could not read run_id from run_now response")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/config")
def config(request: Request):
    return {
        "app_name": os.environ.get("DATABRICKS_APP_NAME", "local"),
        "user": request.headers.get("X-Forwarded-Email", "local-user"),
        "job_configured": bool(JOB_ID),
    }


@app.post("/api/train")
def train():
    if not JOB_ID:
        raise HTTPException(status_code=400, detail="No job is wired to this app yet (that's layer 2).")
    waiter = ws().jobs.run_now(job_id=int(JOB_ID))
    return {"run_id": _extract_run_id(waiter)}


@app.get("/api/runs/{run_id}")
def run_status(run_id: int):
    run = ws().jobs.get_run(run_id=run_id)
    state = run.state
    life = state.life_cycle_state.value if state and state.life_cycle_state else None
    result_state = state.result_state.value if state and state.result_state else None

    body = {
        "run_id": run_id,
        "life_cycle_state": life,
        "result_state": result_state,
        "state_message": state.state_message if state else None,
        "run_page_url": run.run_page_url,
        "done": life in TERMINAL_STATES,
        "result": None,
    }

    if result_state == "SUCCESS" and run.tasks:
        output = ws().jobs.get_run_output(run_id=run.tasks[0].run_id)
        if output.notebook_output and output.notebook_output.result:
            body["result"] = json.loads(output.notebook_output.result)
    return body


@app.get("/api/feature")
def get_feature():
    """Participant feature (app/feature.py). A broken feature never crashes the app."""
    try:
        import feature  # imported here so even a syntax error in feature.py can't stop the app starting
        return feature.get_feature(ws(), JOB_ID)
    except Exception as e:
        return {"title": "Feature error", "description": f"{type(e).__name__}: {e}",
                "columns": [], "rows": [], "chart": None}


@app.get("/api/db/ping")
def db_ping():
    """Check the Lakebase connection from inside the app."""
    try:
        import db
        n = db.query("SELECT count(*) AS n FROM lseg_demo.sync_price")[0]["n"]
        feedback = db.query("SELECT count(*) AS n FROM public.prediction_feedback")[0]["n"]
        return {"ok": True, "sync_price_rows": n, "prediction_feedback_rows": feedback,
                "pg_user": os.environ.get("PGUSER"), "pg_host": os.environ.get("PGHOST")}
    except Exception as e:
        env = sorted(k for k in os.environ if k.startswith(("PG", "LAKEBASE")))
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e} (env: {env})")


# Serve the prebuilt React app (must be registered after the /api routes)
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
else:
    @app.get("/")
    def no_frontend():
        return {"message": "Frontend not built. Run `npm run build` in frontend/ and commit app/static."}
