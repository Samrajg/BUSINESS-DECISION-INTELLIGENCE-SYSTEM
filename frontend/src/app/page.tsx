"use client";

import React, { useEffect, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

type Tab = "upload" | "investigation" | "simulation" | "history";

interface DatasetItem {
  id: string;
  filename: string;
  domain: string;
  row_count: number;
  column_count: number;
  profile: {
    key_identifiers?: string[];
    quality_status?: string;
    completeness_pct?: number;
    issues?: string[];
  };
}

interface InvestigationResult {
  id: string;
  status: string;
  objective: string;
  execution_time_sec: number;
  evidence_coverage: number;
  agent_trace: { agent: string; status: string; summary: string }[];
  kpis: {
    total_revenue?: number;
    total_records_analyzed?: number;
    total_orders?: number;
    stockout_skus?: number;
  };
  anomalies: { dataset: string; metric: string; method: string; severity: string; description: string }[];
  root_causes: { title: string; confidence: string; description: string; evidence: string[] }[];
  simulations: {
    strategy_name: string;
    description: string;
    projected_revenue_lift_pct: number;
    projected_net_impact: number;
    estimated_cost: number;
    risk_level: string;
    critic_status: string;
    prob_positive_roi_pct: number;
  }[];
  critic_verdict: {
    status: string;
    recommended_strategy: string;
    notes: string;
    limitations: string;
  };
}

interface DecisionItem {
  id: string;
  investigation_id: string;
  selected_strategy: string;
  expected_outcome: string;
  actual_outcome: string;
  outcome_status: string;
  impact_score: number | null;
  feedback_notes: string;
  created_at: string;
}

export default function ABDISDashboard() {
  const [activeTab, setActiveTab] = useState<Tab>("upload");
  const [datasets, setDatasets] = useState<DatasetItem[]>([]);
  const [objective, setObjective] = useState(
    "Investigate Q2 revenue decline in the South region, correlate with inventory stockouts and customer churn, and recommend recovery strategies within a 15% budget cap."
  );
  const [constraints, setConstraints] = useState("Max budget 15% of baseline revenue ($25,000)");
  const [industry, setIndustry] = useState("Retail / E-Commerce");
  const [uploading, setUploading] = useState(false);
  const [running, setRunning] = useState(false);
  const [investigation, setInvestigation] = useState<InvestigationResult | null>(null);
  const [decisions, setDecisions] = useState<DecisionItem[]>([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [localModel, setLocalModel] = useState("qwen2.5:7b (Ollama)");

  const fetchDatasets = async () => {
    try {
      const res = await fetch(`${API_BASE}/datasets`);
      if (res.ok) setDatasets(await res.json());
    } catch {
      // backend may still be starting
    }
  };

  const fetchDecisions = async () => {
    try {
      const res = await fetch(`${API_BASE}/decisions`);
      if (res.ok) setDecisions(await res.json());
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    fetchDatasets();
    fetchDecisions();
    fetch(`${API_BASE}/health`)
      .then((r) => r.json())
      .then((d) => {
        if (d?.local_model) setLocalModel(`${d.local_model} (Ollama)`);
      })
      .catch(() => {});
  }, []);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    setUploading(true);
    setStatusMsg("");
    try {
      for (const file of Array.from(files)) {
        const formData = new FormData();
        formData.append("file", file);
        const res = await fetch(`${API_BASE}/datasets/upload`, {
          method: "POST",
          body: formData,
        });
        if (!res.ok) throw new Error(`Failed to upload ${file.name}`);
      }
      await fetchDatasets();
      setStatusMsg("Datasets uploaded and profiled successfully.");
    } catch (err: unknown) {
      setStatusMsg(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleRunInvestigation = async () => {
    if (datasets.length === 0) {
      setStatusMsg("Please upload at least one CSV or Excel dataset first.");
      return;
    }
    setRunning(true);
    setStatusMsg("Running 7-agent LangGraph investigation...");
    try {
      const res = await fetch(`${API_BASE}/investigations/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          objective,
          constraints,
          industry,
          dataset_ids: datasets.map((d) => d.id),
        }),
      });
      if (!res.ok) throw new Error("Investigation failed");
      const data: InvestigationResult = await res.json();
      setInvestigation(data);
      setActiveTab("investigation");
      setStatusMsg(`Investigation completed in ${data.execution_time_sec}s.`);
    } catch (err: unknown) {
      setStatusMsg(err instanceof Error ? err.message : "Investigation error");
    } finally {
      setRunning(false);
    }
  };

  const handleApproveStrategy = async () => {
    if (!investigation) return;
    const rec = investigation.critic_verdict?.recommended_strategy || "Top Strategy";
    const res = await fetch(`${API_BASE}/decisions/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        investigation_id: investigation.id,
        selected_strategy: rec,
        expected_outcome: investigation.critic_verdict?.notes || "",
      }),
    });
    if (res.ok) {
      await fetchDecisions();
      setActiveTab("history");
      setStatusMsg("Decision approved and saved to Decision History.");
    }
  };

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-900 text-slate-100 flex flex-col justify-between p-5">
        <div>
          <div className="mb-8">
            <h1 className="text-lg font-bold tracking-tight text-white">ABDIS Platform</h1>
            <p className="text-xs text-slate-400">Local-First Decision Intelligence</p>
          </div>
          <nav className="space-y-2 text-sm">
            {[
              { id: "upload", label: "1. Data Upload & Profiling" },
              { id: "investigation", label: "2. Agent Investigation" },
              { id: "simulation", label: "3. What-If Simulation" },
              { id: "history", label: "4. Decision History" },
            ].map((item) => (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id as Tab)}
                className={`w-full text-left px-3 py-2.5 rounded-lg transition ${
                  activeTab === item.id
                    ? "bg-blue-600 text-white font-medium"
                    : "text-slate-300 hover:bg-slate-800"
                }`}
              >
                {item.label}
              </button>
            ))}
          </nav>
        </div>
        <div className="pt-4 border-t border-slate-800 text-xs text-emerald-400 flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-emerald-400 inline-block" />
          <span>Local Mode: {localModel}</span>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-8 overflow-y-auto">
        <header className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-slate-900">
              {activeTab === "upload" && "Main Dashboard & Business Dataset Upload"}
              {activeTab === "investigation" && "Multi-Agent Investigation & Root-Cause Analysis"}
              {activeTab === "simulation" && "What-If Scenario Simulation & Decision Report"}
              {activeTab === "history" && "Decision History & Feedback Evaluation"}
            </h2>
            {statusMsg && <p className="text-sm text-blue-600 mt-1">{statusMsg}</p>}
          </div>
          <button
            onClick={handleRunInvestigation}
            disabled={running}
            className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:bg-slate-400 text-white font-medium text-sm shadow-sm transition"
          >
            {running ? "Running Multi-Agent Pipeline..." : "Run Multi-Agent Investigation"}
          </button>
        </header>

        {/* Tab 1: Upload & Profiling */}
        {activeTab === "upload" && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
                <h3 className="font-semibold text-slate-800 mb-3">Upload Business Datasets (CSV / Excel)</h3>
                <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 rounded-lg p-8 cursor-pointer hover:border-blue-500 transition">
                  <span className="text-sm font-medium text-slate-700">
                    {uploading ? "Uploading & Profiling..." : "Click to select CSV or Excel files"}
                  </span>
                  <span className="text-xs text-slate-400 mt-1">
                    Supports Sales, Inventory, Customer, and Financial datasets
                  </span>
                  <input type="file" multiple accept=".csv,.xlsx,.xls" onChange={handleFileUpload} className="hidden" />
                </label>
              </div>

              <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-3">
                <h3 className="font-semibold text-slate-800">Define Business Objective & Constraints</h3>
                <textarea
                  value={objective}
                  onChange={(e) => setObjective(e.target.value)}
                  rows={3}
                  className="w-full border border-slate-300 rounded-lg p-2.5 text-sm"
                  placeholder="Describe the business problem to investigate..."
                />
                <div className="grid grid-cols-2 gap-3">
                  <input
                    value={constraints}
                    onChange={(e) => setConstraints(e.target.value)}
                    className="border border-slate-300 rounded-lg p-2 text-sm"
                    placeholder="Constraints (e.g. 15% budget cap)"
                  />
                  <input
                    value={industry}
                    onChange={(e) => setIndustry(e.target.value)}
                    className="border border-slate-300 rounded-lg p-2 text-sm"
                    placeholder="Industry"
                  />
                </div>
              </div>
            </div>

            <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm">
              <h3 className="font-semibold text-slate-800 mb-4">Data Intelligence Agent — Automated Profiling & Quality Check</h3>
              {datasets.length === 0 ? (
                <p className="text-sm text-slate-500">No datasets uploaded yet.</p>
              ) : (
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-50 text-slate-600 border-b">
                    <tr>
                      <th className="py-2.5 px-3">Dataset</th>
                      <th className="py-2.5 px-3">Domain</th>
                      <th className="py-2.5 px-3">Rows</th>
                      <th className="py-2.5 px-3">Key Identifiers</th>
                      <th className="py-2.5 px-3">Quality Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {datasets.map((d) => (
                      <tr key={d.id}>
                        <td className="py-2.5 px-3 font-medium">{d.filename}</td>
                        <td className="py-2.5 px-3 capitalize">{d.domain}</td>
                        <td className="py-2.5 px-3">{d.row_count.toLocaleString()}</td>
                        <td className="py-2.5 px-3 text-slate-600">
                          {(d.profile?.key_identifiers || []).slice(0, 4).join(", ") || "—"}
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="px-2 py-1 rounded-full text-xs bg-emerald-50 text-emerald-700 font-medium">
                            {d.profile?.quality_status || "Verified"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        )}

        {/* Tab 2: Investigation */}
        {activeTab === "investigation" && (
          <div className="space-y-6">
            {!investigation ? (
              <div className="bg-white p-8 rounded-xl border text-center text-slate-500">
                Run a multi-agent investigation to view KPIs, agent trace, and root-cause findings.
              </div>
            ) : (
              <>
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="bg-white p-4 rounded-xl border shadow-sm">
                    <p className="text-xs text-slate-500">Total Revenue Analyzed</p>
                    <p className="text-2xl font-bold mt-1">
                      ${(investigation.kpis.total_revenue || 0).toLocaleString()}
                    </p>
                  </div>
                  <div className="bg-white p-4 rounded-xl border shadow-sm">
                    <p className="text-xs text-slate-500">Anomalies Detected</p>
                    <p className="text-2xl font-bold mt-1 text-amber-600">{investigation.anomalies.length}</p>
                  </div>
                  <div className="bg-white p-4 rounded-xl border shadow-sm">
                    <p className="text-xs text-slate-500">Stockout SKUs</p>
                    <p className="text-2xl font-bold mt-1 text-rose-600">{investigation.kpis.stockout_skus || 0}</p>
                  </div>
                  <div className="bg-white p-4 rounded-xl border shadow-sm">
                    <p className="text-xs text-slate-500">Evidence Coverage</p>
                    <p className="text-2xl font-bold mt-1 text-emerald-600">{investigation.evidence_coverage}%</p>
                  </div>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div className="bg-white p-6 rounded-xl border shadow-sm">
                    <h3 className="font-semibold mb-4">LangGraph Agent Pipeline</h3>
                    <div className="space-y-3">
                      {investigation.agent_trace.map((step, i) => (
                        <div key={i} className="flex items-start justify-between border-b pb-2 last:border-0">
                          <div>
                            <p className="text-sm font-medium">{step.agent}</p>
                            <p className="text-xs text-slate-500">{step.summary}</p>
                          </div>
                          <span className="text-xs px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 font-medium">
                            {step.status}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="bg-white p-6 rounded-xl border shadow-sm">
                    <h3 className="font-semibold mb-4">Cross-Departmental Root-Cause Findings</h3>
                    <div className="space-y-4">
                      {investigation.root_causes.map((rc, i) => (
                        <div key={i} className="p-4 rounded-lg bg-slate-50 border">
                          <div className="flex justify-between items-center mb-1">
                            <h4 className="font-semibold text-sm">{rc.title}</h4>
                            <span className="text-xs px-2 py-0.5 rounded bg-blue-100 text-blue-800">
                              Confidence: {rc.confidence}
                            </span>
                          </div>
                          <p className="text-sm text-slate-700 mb-2">{rc.description}</p>
                          <ul className="list-disc list-inside text-xs text-slate-500 space-y-1">
                            {rc.evidence.map((ev, j) => (
                              <li key={j}>{ev}</li>
                            ))}
                          </ul>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* Tab 3: What-If Simulation */}
        {activeTab === "simulation" && (
          <div className="space-y-6">
            {!investigation ? (
              <div className="bg-white p-8 rounded-xl border text-center text-slate-500">
                Run an investigation first to compare Monte Carlo scenario simulations.
              </div>
            ) : (
              <>
                <div className="bg-white p-6 rounded-xl border shadow-sm">
                  <div className="flex justify-between items-center mb-4">
                    <h3 className="font-semibold">Monte Carlo Scenario Comparison (1,000 Iterations)</h3>
                    <button
                      onClick={handleApproveStrategy}
                      className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-medium"
                    >
                      Approve & Track Outcome
                    </button>
                  </div>
                  <table className="w-full text-sm text-left">
                    <thead className="bg-slate-50 border-b text-slate-600">
                      <tr>
                        <th className="py-2.5 px-3">Strategy</th>
                        <th className="py-2.5 px-3">Projected Lift</th>
                        <th className="py-2.5 px-3">Net Impact</th>
                        <th className="py-2.5 px-3">Estimated Cost</th>
                        <th className="py-2.5 px-3">Risk</th>
                        <th className="py-2.5 px-3">Critic Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {investigation.simulations.map((s, i) => (
                        <tr key={i}>
                          <td className="py-3 px-3 font-medium">{s.strategy_name}</td>
                          <td className="py-3 px-3 text-emerald-700 font-medium">+{s.projected_revenue_lift_pct}%</td>
                          <td className="py-3 px-3">${s.projected_net_impact.toLocaleString()}</td>
                          <td className="py-3 px-3">${s.estimated_cost.toLocaleString()}</td>
                          <td className="py-3 px-3">{s.risk_level}</td>
                          <td className="py-3 px-3">
                            <span
                              className={`px-2 py-1 rounded-full text-xs font-medium ${
                                s.critic_status === "Recommended"
                                  ? "bg-emerald-50 text-emerald-700"
                                  : "bg-amber-50 text-amber-700"
                              }`}
                            >
                              {s.critic_status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="bg-white p-6 rounded-xl border shadow-sm">
                  <h3 className="font-semibold mb-2">Decision Critic Agent — Verification & Limitations</h3>
                  <p className="text-sm text-slate-700">{investigation.critic_verdict.notes}</p>
                  <p className="text-xs text-slate-500 mt-2">
                    <strong>Limitations:</strong> {investigation.critic_verdict.limitations}
                  </p>
                </div>
              </>
            )}
          </div>
        )}

        {/* Tab 4: Decision History */}
        {activeTab === "history" && (
          <div className="bg-white p-6 rounded-xl border shadow-sm">
            <h3 className="font-semibold mb-4">Approved Decisions & Outcome Tracking</h3>
            {decisions.length === 0 ? (
              <p className="text-sm text-slate-500">No approved decisions yet.</p>
            ) : (
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 border-b text-slate-600">
                  <tr>
                    <th className="py-2.5 px-3">Decision ID</th>
                    <th className="py-2.5 px-3">Selected Strategy</th>
                    <th className="py-2.5 px-3">Status</th>
                    <th className="py-2.5 px-3">Expected Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {decisions.map((d) => (
                    <tr key={d.id}>
                      <td className="py-2.5 px-3 font-mono text-xs">{d.id}</td>
                      <td className="py-2.5 px-3 font-medium">{d.selected_strategy}</td>
                      <td className="py-2.5 px-3 capitalize">{d.outcome_status}</td>
                      <td className="py-2.5 px-3 text-slate-600">{d.expected_outcome}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
