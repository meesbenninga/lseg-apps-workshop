import { useEffect, useState } from "react";

const box = { border: "1px solid #ddd", borderRadius: 8, padding: 16, marginBottom: 16 };

function Chart({ points }) {
  if (!points?.length) return null;
  const W = 640, H = 220, P = 30;
  const vals = points.flatMap((p) => [p.actual, p.predicted]);
  const min = Math.min(...vals), max = Math.max(...vals);
  const x = (i) => P + (i * (W - 2 * P)) / Math.max(points.length - 1, 1);
  const y = (v) => H - P - ((v - min) * (H - 2 * P)) / (max - min || 1);
  const line = (key) => points.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p[key])}`).join(" ");
  return (
    <svg width={W} height={H} style={{ background: "#fafafa" }}>
      <path d={line("actual")} fill="none" stroke="#919191" strokeWidth="1.5" />
      <path d={line("predicted")} fill="none" stroke="#077A9D" strokeWidth="2" />
      <text x={P} y={16} fontSize="12" fill="#919191">actual</text>
      <text x={P + 60} y={16} fontSize="12" fill="#077A9D">predicted</text>
    </svg>
  );
}

function BarChart({ bars }) {
  if (!bars?.length) return null;
  const W = 640, H = 200, P = 30, LABEL = 18;
  const max = Math.max(...bars.map((b) => b.value), 0) || 1;
  const slot = (W - 2 * P) / bars.length;
  const bw = Math.min(slot * 0.7, 60);
  return (
    <svg width={W} height={H} style={{ background: "#fafafa" }}>
      {bars.map((b, i) => {
        const h = Math.max(((H - 2 * P - LABEL) * Math.max(b.value, 0)) / max, 1);
        const x = P + i * slot + (slot - bw) / 2;
        const y = H - P - LABEL - h;
        return (
          <g key={i}>
            <rect x={x} y={y} width={bw} height={h} fill="#077A9D" />
            <text x={x + bw / 2} y={y - 4} fontSize="11" textAnchor="middle" fill="#333">{b.value}</text>
            <text x={x + bw / 2} y={H - P} fontSize="11" textAnchor="middle" fill="#919191">{b.label}</text>
          </g>
        );
      })}
    </svg>
  );
}

const cell = { borderBottom: "1px solid #eee", padding: "4px 8px", textAlign: "left" };

function FeatureCard() {
  const [feat, setFeat] = useState(null);
  const [loading, setLoading] = useState(false);

  async function load() {
    setLoading(true);
    try {
      const r = await fetch("/api/feature");
      setFeat(await r.json());
    } catch (e) {
      setFeat({ title: "Feature error", description: String(e) });
    }
    setLoading(false);
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div style={box}>
      <b>Your feature</b>{" "}
      <button onClick={load} disabled={loading} style={{ marginLeft: 8 }}>
        {loading ? "Loading…" : "Refresh"}
      </button>
      {feat && (
        <div style={{ marginTop: 12 }}>
          <h3 style={{ margin: "0 0 4px" }}>{feat.title}</h3>
          {feat.description && <div style={{ color: "#555", marginBottom: 8 }}>{feat.description}</div>}
          {feat.columns?.length > 0 && (
            <table style={{ borderCollapse: "collapse", marginBottom: 12 }}>
              <thead>
                <tr>{feat.columns.map((c, i) => <th key={i} style={cell}>{c}</th>)}</tr>
              </thead>
              <tbody>
                {(feat.rows || []).map((row, i) => (
                  <tr key={i}>{row.map((v, j) => <td key={j} style={cell}>{String(v)}</td>)}</tr>
                ))}
              </tbody>
            </table>
          )}
          <BarChart bars={feat.chart} />
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [cfg, setCfg] = useState(null);
  const [run, setRun] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch("/api/config").then((r) => r.json()).then(setCfg).catch((e) => setError(String(e)));
  }, []);

  // Poll the run every 3s until it is done
  useEffect(() => {
    if (!run?.run_id || run.done) return;
    const t = setTimeout(async () => {
      try {
        const r = await fetch(`/api/runs/${run.run_id}`);
        setRun(await r.json());
      } catch (e) {
        setError(String(e));
      }
    }, 3000);
    return () => clearTimeout(t);
  }, [run]);

  async function train() {
    setError(null);
    setRun({ life_cycle_state: "SUBMITTING" });
    const r = await fetch("/api/train", { method: "POST" });
    const body = await r.json();
    if (!r.ok) {
      setError(body.detail || "Failed to start job");
      setRun(null);
      return;
    }
    setRun({ run_id: body.run_id, life_cycle_state: "PENDING", done: false });
  }

  const res = run?.result;
  return (
    <div style={{ fontFamily: "system-ui, sans-serif", maxWidth: 760, margin: "32px auto" }}>
      <h1>LSEG Apps Workshop</h1>

      <div style={box}>
        <b>Layer 1 – the app is running ✅</b>
        <div>App: {cfg?.app_name ?? "…"}</div>
        <div>Signed in as: {cfg?.user ?? "…"}</div>
      </div>

      <div style={box}>
        <b>Layer 2 – train a model from the UI</b>
        {cfg && !cfg.job_configured && (
          <p>No job wired yet. Check out <code>layer-2</code> and redeploy.</p>
        )}
        <p>
          <button onClick={train} disabled={!cfg?.job_configured || (run && !run.done)}>
            Train model
          </button>
        </p>
        {run && (
          <div>
            Status: {run.life_cycle_state} {run.result_state ? `/ ${run.result_state}` : ""}
            {run.run_page_url && (
              <> · <a href={run.run_page_url} target="_blank" rel="noreferrer">open run</a></>
            )}
            {run.state_message && <div style={{ color: "#919191" }}>{run.state_message}</div>}
          </div>
        )}
        {res && (
          <div style={{ marginTop: 12 }}>
            <div>Model: {res.model_lib}</div>
            <div>
              RMSE {res.metrics.rmse.toFixed(4)} · MAE {res.metrics.mae.toFixed(4)} · R²{" "}
              {res.metrics.r2.toFixed(3)} · mean daily IC {res.metrics.mean_daily_ic.toFixed(3)}
            </div>
            <div>Training time: {res.train_seconds.toFixed(1)}s on {res.n_train_rows} rows</div>
            <h3>Predicted vs actual ({res.chart_asset})</h3>
            <Chart points={res.chart} />
            {res.mlflow_note && <div style={{ color: "#919191" }}>{res.mlflow_note}</div>}
          </div>
        )}
        {error && <div style={{ color: "#FF3621" }}>{error}</div>}
      </div>

      <FeatureCard />
    </div>
  );
}
