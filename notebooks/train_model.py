# Databricks notebook source
# MAGIC %md
# MAGIC # Train a return-prediction model on synthetic data
# MAGIC No tables, no installs: data is generated in memory, XGBoost is used if available, else scikit-learn.

# COMMAND ----------

dbutils.widgets.text("n_days", "750")
dbutils.widgets.text("n_assets", "40")
dbutils.widgets.text("seed", "42")
n_days = int(dbutils.widgets.get("n_days"))
n_assets = int(dbutils.widgets.get("n_assets"))
seed = int(dbutils.widgets.get("seed"))

# COMMAND ----------

# Pre-flight: what is available in this serverless environment?
import sys, json, time
import numpy as np
import pandas as pd

try:
    import xgboost as xgb
    MODEL_LIB = f"xgboost {xgb.__version__}"
except ImportError:
    xgb = None
    import sklearn
    from sklearn.ensemble import HistGradientBoostingRegressor
    MODEL_LIB = f"scikit-learn {sklearn.__version__} HistGradientBoosting (xgboost not available)"
print("python", sys.version.split()[0], "| numpy", np.__version__, "| pandas", pd.__version__)
print("model library:", MODEL_LIB)

# COMMAND ----------

# Synthetic factor data: n_days x n_assets rows, next-period return as target
rng = np.random.default_rng(seed)
dates = pd.bdate_range("2022-01-03", periods=n_days)
assets = [f"A{i:03d}" for i in range(n_assets)]
n = n_days * n_assets

df = pd.DataFrame({
    "date": np.repeat(dates, n_assets),
    "asset": np.tile(assets, n_days),
})
features = ["momentum", "value", "quality", "size", "volatility", "carry"]
for f in features:
    df[f] = rng.standard_normal(n)

df["fwd_return"] = (
    0.020 * df["momentum"]
    + 0.015 * df["value"]
    + 0.010 * df["quality"]
    - 0.008 * df["size"]
    - 0.012 * df["volatility"] * np.abs(df["momentum"])
    + 0.010 * np.tanh(df["carry"])
    + rng.normal(0, 0.05, n)
)
print(df.shape)

# COMMAND ----------

# Time-based split (no look-ahead): first 80% of dates train, rest test
cut = dates[int(len(dates) * 0.8)]
train_df = df[df["date"] < cut]
test_df = df[df["date"] >= cut].copy()

if xgb is not None:
    model = xgb.XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8, n_jobs=-1)
else:
    model = HistGradientBoostingRegressor(max_iter=300, max_depth=4, learning_rate=0.05)

t0 = time.time()
model.fit(train_df[features], train_df["fwd_return"])
train_seconds = time.time() - t0
test_df["pred"] = model.predict(test_df[features])

# COMMAND ----------

err = test_df["pred"] - test_df["fwd_return"]
rmse = float(np.sqrt(np.mean(err ** 2)))
mae = float(np.mean(np.abs(err)))
ss_res = float(np.sum(err ** 2))
ss_tot = float(np.sum((test_df["fwd_return"] - test_df["fwd_return"].mean()) ** 2))
r2 = 1.0 - ss_res / ss_tot

# Daily information coefficient (rank correlation across assets per day)
daily_ic = test_df.groupby("date").apply(
    lambda g: g["pred"].rank().corr(g["fwd_return"].rank())
)
mean_ic = float(daily_ic.mean())

chart_asset = assets[0]
chart = (
    test_df[test_df["asset"] == chart_asset]
    .tail(120)[["date", "fwd_return", "pred"]]
    .rename(columns={"fwd_return": "actual", "pred": "predicted"})
)
chart_points = [
    {"date": d.strftime("%Y-%m-%d"), "actual": float(a), "predicted": float(p)}
    for d, a, p in chart.itertuples(index=False)
]
print(f"RMSE {rmse:.4f}  MAE {mae:.4f}  R2 {r2:.3f}  mean IC {mean_ic:.3f}  ({train_seconds:.1f}s)")

# COMMAND ----------

# Optional: log params/metrics to MLflow in the user's own folder (never fails the job)
mlflow_note = None
try:
    import mlflow
    user = spark.sql("SELECT current_user()").first()[0]
    mlflow.set_experiment(f"/Users/{user}/lseg-workshop-experiment")
    with mlflow.start_run(run_name="ui-triggered-training") as r:
        mlflow.log_params({"model_lib": MODEL_LIB, "n_days": n_days, "n_assets": n_assets, "seed": seed})
        mlflow.log_metrics({"rmse": rmse, "mae": mae, "r2": r2, "mean_daily_ic": mean_ic})
    mlflow_note = f"Logged to MLflow experiment /Users/{user}/lseg-workshop-experiment (run {r.info.run_id})"
except Exception as e:
    mlflow_note = f"MLflow logging skipped: {type(e).__name__}"
print(mlflow_note)

# COMMAND ----------

result = {
    "model_lib": MODEL_LIB,
    "metrics": {"rmse": rmse, "mae": mae, "r2": r2, "mean_daily_ic": mean_ic},
    "train_seconds": float(train_seconds),
    "n_train_rows": int(len(train_df)),
    "chart_asset": chart_asset,
    "chart": chart_points,
    "mlflow_note": mlflow_note,
}
dbutils.notebook.exit(json.dumps(result))
