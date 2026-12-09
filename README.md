# LSEG Apps Workshop

React + FastAPI app deployed with the Databricks CLI, with an ML job triggered from the UI.

## 0. One-time setup (5 min)
```bash
databricks -v                                         # needs 0.229.0+ (latest recommended)
databricks auth login --host <workspace-url> --profile lseg
databricks current-user me --profile lseg             # sanity check
```

## 1. Get the code
```bash
git clone https://github.com/meesbenninga/lseg-apps-workshop.git
cd lseg-apps-workshop
git checkout layer-1
```

## 2. Deploy the app (Layer 1)
```bash
# macOS/Linux:
export DATABRICKS_CONFIG_PROFILE=lseg
export BUNDLE_VAR_suffix=<your initials, lowercase, max 8>
# Windows PowerShell:
#   $env:DATABRICKS_CONFIG_PROFILE="lseg"; $env:BUNDLE_VAR_suffix="<initials>"

databricks bundle validate
databricks bundle deploy
databricks bundle run workshop_app      # starts the app, prints the URL
# Open the URL -> "Layer 1 – the app is running"
```

## 3. Wire the ML job (Layer 2)
```bash
git checkout layer-2
databricks bundle deploy
databricks bundle run workshop_app
# In the app: click "Train model" -> status -> metrics + predicted-vs-actual chart
```

## 4. (Optional) Run locally
```bash
# Terminal 1 - backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cd app && uvicorn main:app --reload --port 8000
# Terminal 2 - frontend
cd frontend && npm install && npm start             # http://localhost:5173
# (Layer 2 locally: also set TRAIN_JOB_ID to the job id from `databricks bundle summary`)
```

## 5. Add your own feature
Every app has a "Your feature" card. It shows whatever `app/feature.py` returns,
so you only edit that one Python file. No React, no npm, no new packages.
```bash
git checkout -b feature/<initials>
# edit app/feature.py - e.g. with Copilot
databricks bundle deploy
databricks bundle run workshop_app
# share your app URL in the chat
```
Ideas (one Copilot prompt each):
- Show a table of 10 synthetic stocks with random returns and a bar chart of the top 5
- Show which user is signed in and what time the app was started
- Show the metrics of my most recent successful training run

Use only the Python standard library and `databricks-sdk`. If your feature breaks,
the card shows "Feature error" and the rest of the app keeps working.

## 6. Clean up
```bash
databricks bundle destroy
```

## Fallback: no CLI on your laptop
Workspace > your home folder > Create > Git folder > paste the GitHub URL >
switch to tag layer-1 > open the bundle and deploy from the workspace UI.
