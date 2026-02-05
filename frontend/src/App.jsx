import { useMemo, useState } from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
} from "recharts";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [file, setFile] = useState(null);

  const [loadingPreview, setLoadingPreview] = useState(false);
  const [loadingAnalyze, setLoadingAnalyze] = useState(false);
  const [loadingExplain, setLoadingExplain] = useState(false);
  const [loadingChat, setLoadingChat] = useState(false);

  const [error, setError] = useState("");
  const [preview, setPreview] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [explainText, setExplainText] = useState("");

  // ✅ Chat states
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");
  const [chatCitations, setChatCitations] = useState([]);

  // ---------- Fintech UI Styles (only styling/layout; no logic changes) ----------
  const S = {
    page: {
      minHeight: "100vh",
      background: "#f7f9fc",
      padding: "28px 16px",
      fontFamily:
        'ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, "Apple Color Emoji","Segoe UI Emoji"',
      color: "#0f172a",
    },
    // ✅ Responsive container that grows on fullscreen
    container: {
      width: "min(1400px, 96vw)",
      margin: "0 auto",
    },
    headerRow: {
      display: "flex",
      alignItems: "flex-end",
      justifyContent: "space-between",
      gap: 16,
      flexWrap: "wrap",
      marginBottom: 14,
    },
    title: {
      fontSize: 28,
      fontWeight: 800,
      letterSpacing: "-0.02em",
      margin: 0,
    },
    subtitle: {
      marginTop: 6,
      marginBottom: 0,
      color: "#475569",
      lineHeight: 1.4,
      maxWidth: 900,
    },
    badge: {
      display: "inline-flex",
      alignItems: "center",
      gap: 8,
      padding: "8px 12px",
      borderRadius: 999,
      border: "1px solid #e2e8f0",
      background: "#ffffff",
      boxShadow: "0 2px 10px rgba(15, 23, 42, 0.06)",
      color: "#334155",
      fontSize: 12,
      fontWeight: 600,
      whiteSpace: "nowrap",
    },
    card: {
      background: "#ffffff",
      border: "1px solid #e2e8f0",
      borderRadius: 14,
      boxShadow: "0 8px 24px rgba(15, 23, 42, 0.06)",
      padding: 14,
    },
    section: { marginTop: 22 },
    sectionTitle: {
      fontSize: 18,
      fontWeight: 800,
      color: "#0f172a",
      margin: "0 0 10px 0",
      letterSpacing: "-0.01em",
    },
    form: {
      marginTop: 10,
      display: "flex",
      gap: 12,
      alignItems: "center",
      flexWrap: "wrap",
    },
    fileInput: {
      padding: 10,
      borderRadius: 12,
      border: "1px solid #e2e8f0",
      background: "#ffffff",
    },
    btn: {
      padding: "10px 14px",
      borderRadius: 12,
      border: "1px solid #cbd5e1",
      background: "#0f172a",
      color: "#ffffff",
      fontWeight: 700,
      cursor: "pointer",
      boxShadow: "0 10px 20px rgba(15, 23, 42, 0.10)",
    },
    btnGhost: {
      padding: "10px 14px",
      borderRadius: 12,
      border: "1px solid #cbd5e1",
      background: "#ffffff",
      color: "#0f172a",
      fontWeight: 700,
      cursor: "pointer",
    },
    btnDisabled: { opacity: 0.6, cursor: "not-allowed", boxShadow: "none" },
    error: {
      marginTop: 16,
      borderRadius: 12,
      padding: 12,
      background: "#fef2f2",
      border: "1px solid #fecaca",
      color: "#b91c1c",
    },
    tableWrap: {
      overflowX: "auto",
      borderRadius: 12,
      border: "1px solid #e2e8f0",
      background: "#ffffff",
    },
    table: { borderCollapse: "collapse", width: "100%", minWidth: 720 },
    th: {
      textAlign: "left",
      fontSize: 12,
      color: "#475569",
      background: "#f8fafc",
      borderBottom: "1px solid #e2e8f0",
      padding: "10px 12px",
      position: "sticky",
      top: 0,
      zIndex: 1,
    },
    td: {
      fontSize: 13,
      color: "#0f172a",
      borderBottom: "1px solid #f1f5f9",
      padding: "10px 12px",
    },
    subtle: { color: "#64748b" },
    chatBox: {
      border: "1px solid #e2e8f0",
      borderRadius: 14,
      padding: 12,
      background: "#ffffff",
      boxShadow: "0 8px 24px rgba(15, 23, 42, 0.06)",
    },
    chatScroll: {
      maxHeight: 260,
      overflowY: "auto",
      padding: 8,
      background: "#f8fafc",
      borderRadius: 12,
      border: "1px solid #e2e8f0",
    },
    chatForm: { display: "flex", gap: 10, marginTop: 10 },
    chatInput: {
      flex: 1,
      padding: 10,
      borderRadius: 12,
      border: "1px solid #cbd5e1",
      background: "#ffffff",
      outline: "none",
    },
    footer: { marginTop: 30, opacity: 0.75, color: "#475569" },

    // ✅ Responsive grids (these make fullscreen + small screens work)
    grid5: {
      display: "grid",
      gap: 12,
      gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
    },
    grid4: {
      display: "grid",
      gap: 12,
      gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
    },
    grid3: {
      display: "grid",
      gap: 12,
      gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
    },
    grid2: {
      display: "grid",
      gap: 12,
      gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
    },
  };
  // ----------------------------------------------------------------------

  async function callEndpoint(path) {
    setError("");

    if (!file) {
      setError("Please choose a CSV or XLSX file first.");
      return null;
    }

    const formData = new FormData();
    formData.append("file", file);

    const res = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const msg = await res.json().catch(() => ({}));
      throw new Error(msg.detail || `Request failed with status ${res.status}`);
    }

    return await res.json();
  }

  async function handlePreview(e) {
    e.preventDefault();
    setError("");
    setPreview(null);
    setAnalysis(null);
    setExplainText("");

    setLoadingPreview(true);
    try {
      const data = await callEndpoint("/api/upload/preview");
      setPreview(data);
    } catch (err) {
      setError(err.message || "Preview failed.");
    } finally {
      setLoadingPreview(false);
    }
  }

  async function handleAnalyze(e) {
    e.preventDefault();
    setError("");
    setAnalysis(null);
    setExplainText("");

    setLoadingAnalyze(true);
    try {
      const data = await callEndpoint("/api/analyze/basic");
      setAnalysis(data);
    } catch (err) {
      setError(err.message || "Analyze failed.");
    } finally {
      setLoadingAnalyze(false);
    }
  }

  async function handleExplain(e) {
    e.preventDefault();
    setError("");
    setExplainText("");

    if (!file) {
      setError("Please choose a CSV or XLSX file first.");
      return;
    }

    setLoadingExplain(true);
    try {
      const data = await callEndpoint("/api/explain");
      setExplainText(data.explanation || "No explanation returned.");
    } catch (err) {
      setError(err.message || "Explain failed.");
    } finally {
      setLoadingExplain(false);
    }
  }

  async function handleChatSend(e) {
    e.preventDefault();
    setError("");
    setChatCitations([]);

    if (!file) {
      setError("Please upload a CSV/XLSX file first (same file is used for chat).");
      return;
    }

    const question = chatInput.trim();
    if (!question) return;

    // optimistic UI
    const nextMessages = [...chatMessages, { role: "user", content: question }];
    setChatMessages(nextMessages);
    setChatInput("");

    setLoadingChat(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("question", question);
      formData.append("history_json", JSON.stringify(nextMessages));

      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const msg = await res.json().catch(() => ({}));
        throw new Error(msg.detail || `Chat failed with status ${res.status}`);
      }

      const data = await res.json();

      setChatMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.answer || "No answer returned." },
      ]);

      setChatCitations(data.citations || []);
    } catch (err) {
      setError(err.message || "Chat failed.");
    } finally {
      setLoadingChat(false);
    }
  }

  const summary = analysis?.metrics?.summary;
  const cashflow = analysis?.metrics?.cashflow;
  const wc = cashflow?.working_capital;

  // ✅ NEW: credit block
  const credit = analysis?.metrics?.credit;

  // ✅ Bar chart data
  const revenueExpenseBarData = useMemo(() => {
    if (!summary) return [];
    return [
      {
        name: "Totals",
        Revenue: Number(summary.revenue || 0),
        Expenses: Number(summary.expenses || 0),
        Net: Number(summary.net || 0),
      },
    ];
  }, [summary]);

  return (
    <div style={S.page}>
      <div style={S.container}>
        <div style={S.headerRow}>
          <div>
            <h1 style={S.title}>Finance Assessment Tool</h1>
            <p style={S.subtitle}>
              Upload a CSV/XLSX export to preview, analyze, chat with your document, and get AI
              explanations using Ollama.
            </p>
          </div>

          <div style={S.badge}>
            <span style={{ width: 8, height: 8, borderRadius: 999, background: "#22c55e" }} />
            Local AI • Privacy-first • Fintech-ready
          </div>
        </div>

        {/* Upload actions */}
        <div style={{ ...S.card, padding: 16 }}>
          <form style={S.form}>
            <input
              type="file"
              accept=".csv,.xlsx,.xls"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              style={S.fileInput}
            />

            <button
              onClick={handlePreview}
              style={{
                ...S.btnGhost,
                ...(loadingPreview || loadingAnalyze || loadingExplain || loadingChat ? S.btnDisabled : {}),
              }}
              disabled={loadingPreview || loadingAnalyze || loadingExplain || loadingChat}
            >
              {loadingPreview ? "Loading..." : "Upload & Preview"}
            </button>

            <button
              onClick={handleAnalyze}
              style={{
                ...S.btn,
                ...(loadingAnalyze || loadingPreview || loadingExplain || loadingChat ? S.btnDisabled : {}),
              }}
              disabled={loadingAnalyze || loadingPreview || loadingExplain || loadingChat}
            >
              {loadingAnalyze ? "Analyzing..." : "Analyze Basic"}
            </button>

            <button
              onClick={handleExplain}
              style={{
                ...S.btnGhost,
                ...(loadingExplain || loadingPreview || loadingAnalyze || loadingChat ? S.btnDisabled : {}),
              }}
              disabled={loadingExplain || loadingPreview || loadingAnalyze || loadingChat}
            >
              {loadingExplain ? "Thinking..." : "Explain (AI - Ollama)"}
            </button>
          </form>

          {error && (
            <div style={S.error}>
              <b>Error:</b> {error}
            </div>
          )}
        </div>

        {/* ✅ Preview */}
        {preview && (
          <div style={S.section}>
            <div style={{ ...S.card, padding: 16 }}>
              <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", gap: 12 }}>
                <h2 style={S.sectionTitle}>Preview</h2>
                <div style={{ fontSize: 12, color: "#64748b" }}>
                  {preview.filename} • {preview.rows} rows
                </div>
              </div>

              <div style={{ marginBottom: 10, color: "#334155" }}>
                <b>Columns:</b> <span style={S.subtle}>{preview.columns.join(", ")}</span>
              </div>

              <div style={S.tableWrap}>
                <table style={S.table}>
                  <thead>
                    <tr>
                      {preview.columns.map((c) => (
                        <th key={c} style={S.th}>
                          {c}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.preview.map((row, idx) => (
                      <tr key={idx}>
                        {preview.columns.map((c) => (
                          <td key={c} style={S.td}>
                            {String(row[c] ?? "")}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* ✅ Analysis */}
        {analysis && (
          <div style={S.section}>
            <div style={{ ...S.card, padding: 16 }}>
              <h2 style={S.sectionTitle}>Basic Analysis</h2>
              <div style={{ marginBottom: 12, color: "#334155" }}>
                <b>Transactions normalized:</b> <span style={S.subtle}>{analysis.transactions}</span>
              </div>

              {/* ✅ Summary cards */}
              {summary && (
                <div style={S.grid5}>
                  <Metric label="Revenue" value={Number(summary.revenue).toFixed(2)} />
                  <Metric label="Expenses" value={Number(summary.expenses).toFixed(2)} />
                  <Metric label="Net" value={Number(summary.net).toFixed(2)} />
                  <Metric
                    label="Profit Margin"
                    value={(Number(summary.profit_margin) * 100).toFixed(1) + "%"}
                  />
                  <Metric
                    label="Finance Score"
                    value={Number(summary.finance_score).toFixed(0) + "/100"}
                  />
                </div>
              )}

              {/* ✅ Bar Chart */}
              {summary && (
                <Card title="Revenue vs Expenses (Bar Chart)">
                  <div style={{ width: "100%", height: 280 }}>
                    <ResponsiveContainer>
                      <BarChart data={revenueExpenseBarData}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="name" />
                        <YAxis />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="Revenue" fill="#16a34a" />
                        <Bar dataKey="Expenses" fill="#dc2626" />
                        <Bar dataKey="Net" fill="#2563eb" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </Card>
              )}

              {/* ✅ Risk flags */}
              <div style={{ marginTop: 18 }}>
                <h3 style={{ margin: 0, fontSize: 16, fontWeight: 800, color: "#0f172a" }}>
                  Risk Flags
                </h3>
                <div style={{ marginTop: 8, color: "#334155" }}>
                  {analysis.metrics.risk_flags.length === 0 ? (
                    <div style={S.subtle}>No major risks detected in basic checks.</div>
                  ) : (
                    <ul style={{ marginTop: 8 }}>
                      {analysis.metrics.risk_flags.map((f, i) => (
                        <li key={i}>{f}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>

              {/* ✅ Cashflow & Working Capital */}
              {cashflow && wc && (
                <div style={{ marginTop: 24 }}>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 800, color: "#0f172a" }}>
                    Cashflow & Working Capital Insights
                  </h3>

                  <div style={{ marginTop: 10, ...S.grid4 }}>
                    <Metric label="Avg Monthly Inflow" value={Number(wc.avg_monthly_inflow).toFixed(2)} />
                    <Metric label="Avg Monthly Outflow" value={Number(wc.avg_monthly_outflow).toFixed(2)} />
                    <Metric label="Net Monthly Cashflow" value={Number(wc.net_monthly_cashflow).toFixed(2)} />
                    <Metric label="Cash Buffer (Months)" value={Number(wc.cash_buffer_months_estimate).toFixed(2)} />
                  </div>

                  <div style={{ marginTop: 16 }}>
                    <h4 style={{ margin: 0, fontSize: 14, fontWeight: 800, color: "#0f172a" }}>
                      Cashflow Risks
                    </h4>
                    <div style={{ marginTop: 8, color: "#334155" }}>
                      {cashflow.cashflow_risks && cashflow.cashflow_risks.length === 0 ? (
                        <div style={S.subtle}>No major cashflow risks detected.</div>
                      ) : (
                        <ul style={{ marginTop: 8 }}>
                          {(cashflow.cashflow_risks || []).map((r, i) => (
                            <li key={i}>{r}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </div>

                  {cashflow.monthly_cashflow && cashflow.monthly_cashflow.length > 0 && (
                    <div style={{ marginTop: 16 }}>
                      <h4 style={{ margin: 0, fontSize: 14, fontWeight: 800, color: "#0f172a" }}>
                        Monthly Cashflow (Table)
                      </h4>
                      <div style={{ marginTop: 10, ...S.tableWrap }}>
                        <table style={S.table}>
                          <thead>
                            <tr>
                              <th style={S.th}>Month</th>
                              <th style={S.th}>Inflow</th>
                              <th style={S.th}>Outflow</th>
                              <th style={S.th}>Net Cashflow</th>
                            </tr>
                          </thead>
                          <tbody>
                            {cashflow.monthly_cashflow.map((row, idx) => (
                              <tr key={idx}>
                                <td style={S.td}>{row.month}</td>
                                <td style={S.td}>{Number(row.inflow).toFixed(2)}</td>
                                <td style={S.td}>{Number(row.outflow).toFixed(2)}</td>
                                <td style={S.td}>{Number(row.net_cashflow).toFixed(2)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* ✅ NEW: Credit readiness + loan recommendations */}
              {credit && (
                <div style={{ marginTop: 24 }}>
                  <h3 style={{ margin: 0, fontSize: 16, fontWeight: 800, color: "#0f172a" }}>
                    Credit Readiness & Loan Recommendations
                  </h3>

                  <div style={{ marginTop: 10, ...S.grid3 }}>
                    <Metric label="Credit Score" value={Number(credit.credit_score).toFixed(0) + "/100"} />
                    <Metric label="Credit Readiness" value={credit.credit_readiness} />
                    <Metric
                      label="Suggested Focus"
                      value={
                        credit.credit_readiness === "Strong"
                          ? "Lower-cost credit options"
                          : credit.credit_readiness === "Moderate"
                          ? "Improve liquidity + apply"
                          : "Stabilize finances first"
                      }
                    />
                  </div>

                  <div style={{ marginTop: 14 }}>
                    <h4 style={{ margin: 0, fontSize: 14, fontWeight: 800, color: "#0f172a" }}>
                      Why this rating?
                    </h4>
                    <ul style={{ marginTop: 8 }}>
                      {(credit.reasons || []).map((r, i) => (
                        <li key={i}>{r}</li>
                      ))}
                    </ul>
                  </div>

                  <div style={{ marginTop: 14 }}>
                    <h4 style={{ margin: 0, fontSize: 14, fontWeight: 800, color: "#0f172a" }}>
                      Recommended Products
                    </h4>
                    <div style={{ marginTop: 10, ...S.grid2 }}>
                      {(credit.recommended_products || []).map((p, i) => (
                        <div
                          key={i}
                          style={{
                            border: "1px solid #e2e8f0",
                            borderRadius: 14,
                            padding: 12,
                            background: "#ffffff",
                            boxShadow: "0 8px 24px rgba(15, 23, 42, 0.06)",
                          }}
                        >
                          <div style={{ fontWeight: 800, marginBottom: 6, color: "#0f172a" }}>
                            {p.product}
                          </div>
                          <div style={{ color: "#334155" }}>
                            <b>Why:</b> {p.why}
                          </div>
                          <div style={{ color: "#334155" }}>
                            <b>Typical use:</b> {p.typical_use}
                          </div>
                          <div style={{ marginTop: 6, color: "#64748b" }}>
                            <b>Risk note:</b> {p.risk_note}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* ✅ Top expense categories */}
              <div style={{ marginTop: 18 }}>
                <h3 style={{ margin: 0, fontSize: 16, fontWeight: 800, color: "#0f172a" }}>
                  Top Expense Categories
                </h3>
                <div style={{ marginTop: 8, color: "#334155" }}>
                  {analysis.metrics.top_expenses.length === 0 ? (
                    <div style={S.subtle}>No categorized expenses found (or missing category column).</div>
                  ) : (
                    <ul style={{ marginTop: 8 }}>
                      {analysis.metrics.top_expenses.map((x) => (
                        <li key={x.category}>
                          {x.category}: {Number(x.amount).toFixed(2)}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ✅ AI explanation */}
        {explainText && (
          <div style={S.section}>
            <div style={{ ...S.card, padding: 16 }}>
              <h2 style={S.sectionTitle}>AI Explanation (Ollama)</h2>
              <pre
                style={{
                  whiteSpace: "pre-wrap",
                  background: "#f8fafc",
                  padding: 14,
                  borderRadius: 12,
                  border: "1px solid #e2e8f0",
                  color: "#0f172a",
                  margin: 0,
                }}
              >
                {explainText}
              </pre>
            </div>
          </div>
        )}

        {/* ✅ Chat with Document */}
        <div style={S.section}>
          <h2 style={S.sectionTitle}>Chat with Document (Ollama)</h2>

          <div style={S.chatBox}>
            <div style={S.chatScroll}>
              {chatMessages.length === 0 ? (
                <div style={{ opacity: 0.8, color: "#475569" }}>
                  Ask questions like:
                  <ul style={{ marginTop: 8 }}>
                    <li>What is this document about?</li>
                    <li>Which loan is best for me?</li>
                    <li>Am I credit-ready?</li>
                    <li>What are my biggest expenses?</li>
                  </ul>
                </div>
              ) : (
                chatMessages.map((m, idx) => (
                  <div
                    key={idx}
                    style={{
                      marginBottom: 10,
                      padding: 10,
                      borderRadius: 12,
                      background: m.role === "user" ? "#e0f2fe" : "#ffffff",
                      border: "1px solid #e2e8f0",
                    }}
                  >
                    <b style={{ color: "#0f172a" }}>{m.role === "user" ? "You" : "Assistant"}:</b>{" "}
                    <span style={{ whiteSpace: "pre-wrap", color: "#0f172a" }}>{m.content}</span>
                  </div>
                ))
              )}
            </div>

            <form onSubmit={handleChatSend} style={S.chatForm}>
              <input
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Ask a question about your uploaded document..."
                style={S.chatInput}
              />
              <button
                type="submit"
                disabled={loadingChat}
                style={{
                  padding: "10px 14px",
                  borderRadius: 12,
                  border: "1px solid #cbd5e1",
                  background: "#0f172a",
                  color: "#ffffff",
                  fontWeight: 700,
                  cursor: loadingChat ? "not-allowed" : "pointer",
                  opacity: loadingChat ? 0.6 : 1,
                  boxShadow: loadingChat ? "none" : "0 10px 20px rgba(15, 23, 42, 0.10)",
                }}
              >
                {loadingChat ? "Asking..." : "Send"}
              </button>
            </form>

            {chatCitations.length > 0 && (
              <div style={{ marginTop: 12, color: "#334155" }}>
                <b>Evidence chunks used:</b>
                <ul style={{ marginTop: 8 }}>
                  {chatCitations.map((c) => (
                    <li key={c.chunk_id}>
                      CHUNK {c.chunk_id} (score {c.score}): {c.text_preview}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>

        <div style={S.footer}></div>
      </div>
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div
      style={{
        border: "1px solid #e2e8f0",
        borderRadius: 14,
        padding: 12,
        background: "#ffffff",
        boxShadow: "0 8px 24px rgba(15, 23, 42, 0.06)",
      }}
    >
      <div style={{ fontSize: 12, color: "#64748b", fontWeight: 700 }}>{label}</div>
      <div style={{ fontSize: 18, fontWeight: 900, marginTop: 6, color: "#0f172a" }}>{value}</div>
    </div>
  );
}

function Card({ title, children }) {
  return (
    <div
      style={{
        marginTop: 18,
        border: "1px solid #e2e8f0",
        borderRadius: 14,
        padding: 14,
        background: "#ffffff",
        boxShadow: "0 8px 24px rgba(15, 23, 42, 0.06)",
      }}
    >
      <div style={{ fontWeight: 900, marginBottom: 10, color: "#0f172a" }}>{title}</div>
      {children}
    </div>
  );
}


