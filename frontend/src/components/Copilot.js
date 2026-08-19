import React, { useState, useRef, useEffect } from "react";
import { useLocation } from "react-router-dom";
import api from "../lib/api";
import { MODULES, isExecutivePath } from "../lib/modules";
import { Sparkles, X, Send, Loader2 } from "lucide-react";

const HQ_SUGGESTIONS = [
  "Which division needs urgent revenue attention?",
  "Summarise the top 3 undervaluation risks.",
  "What is driving refund SLA breaches?",
  "Recommend staffing actions for overloaded SROs.",
];

const DIVISION_SUGGESTIONS = [
  "Which district in this division is furthest from target?",
  "Which SROs in this division are overloaded?",
  "Summarise pendency and SLA for my division.",
  "Which JDR actions should I assign this week?",
];

const DISTRICT_SUGGESTIONS = [
  "Which SROs in this district are overloaded?",
  "Summarise pendency and SLA for my district.",
  "Which actions should I assign to SROs this week?",
  "What is driving wait time at my offices?",
];

const SRO_SUGGESTIONS = [
  "What is driving wait time at my office?",
  "Summarise pendency and SLA for this SRO.",
  "Which actions should I take this week?",
  "How is utilisation versus capacity at my office?",
];

export default function Copilot() {
  const loc = useLocation();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [msgs, setMsgs] = useState([]);
  const [loading, setLoading] = useState(false);
  const endRef = useRef(null);

  const divisionHome = loc.pathname === "/division" || loc.pathname.startsWith("/division/");
  const districtHome = loc.pathname === "/district" || loc.pathname.startsWith("/district/");
  const sroHome = loc.pathname === "/sro" || loc.pathname.startsWith("/sro/");
  const suggestions = sroHome ? SRO_SUGGESTIONS : (districtHome ? DISTRICT_SUGGESTIONS : (divisionHome ? DIVISION_SUGGESTIONS : HQ_SUGGESTIONS));
  const [playbooks, setPlaybooks] = useState([]);

  const mod = isExecutivePath(loc.pathname)
    ? MODULES.find((m) => m.key === "executive")
    : (MODULES.find((m) => m.path !== "/" && loc.pathname.startsWith(m.path)) || MODULES[0]);

  useEffect(() => {
    if (!open) return;
    api.get(`/copilot/history?module=${mod.key}`).then((r) => {
      const hist = (r.data || []).flatMap((h) => ([
        { role: "user", text: h.message },
        { role: "ai", text: h.reply, degraded: !!h.error },
      ]));
      if (hist.length) setMsgs(hist.slice(-20));
    }).catch(() => {});
    api.get(`/wave/copilot/playbooks/${mod.key}`).then((r) => setPlaybooks(r.data.playbooks || [])).catch(() => setPlaybooks([]));
  }, [open, mod.key]);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs, loading]);

  const send = async (text) => {
    const q = (text ?? input).trim();
    if (!q || loading) return;
    setInput("");
    setMsgs((m) => [...m, { role: "user", text: q }]);
    setLoading(true);
    try {
      const lang = localStorage.getItem("mn_lang") || "en";
      const { data } = await api.post("/copilot/chat", {
        message: q,
        module: mod.key,
        lang,
        geo_level: sroHome ? "sro" : (districtHome ? "district" : (divisionHome ? "division" : undefined)),
      });
      setMsgs((m) => [...m, {
        role: "ai",
        text: data.reply,
        degraded: data.degraded,
        refused: data.refused,
        sources: data.sources,
        disclaimer: data.disclaimer,
        confidence: data.confidence,
        model_version: data.model_version,
        uncertainty: data.uncertainty,
        explanation_ref: data.explanation_ref,
      }]);
    } catch (e) {
      setMsgs((m) => [...m, { role: "ai", text: "Copilot is unavailable right now.", degraded: true }]);
    } finally { setLoading(false); }
  };

  return (
    <>
      <button data-testid="copilot-toggle" onClick={() => setOpen(true)}
        className="fixed bottom-6 right-6 z-40 h-14 w-14 rounded-full flex items-center justify-center shadow-lg"
        style={{ background: "linear-gradient(135deg,#2E6BE6,#D4AF37)", boxShadow: "0 12px 30px -8px rgba(46,107,230,0.7)" }}>
        <Sparkles className="text-white" size={22} />
      </button>

      {open && (
        <div className="fixed inset-0 z-50 flex justify-end" data-testid="copilot-panel">
          <div className="absolute inset-0 bg-black/50" onClick={() => setOpen(false)} />
          <div className="relative w-full max-w-md h-full bg-[var(--surface)] border-l border-[var(--border-hi)] flex flex-col fade-up">
            <div className="h-16 px-5 flex items-center justify-between border-b border-[var(--border)]">
              <div className="flex items-center gap-2.5">
                <div className="h-9 w-9 rounded-lg flex items-center justify-center" style={{ background: "linear-gradient(135deg,#2E6BE6,#D4AF37)" }}>
                  <Sparkles size={18} className="text-white" />
                </div>
                <div className="leading-tight">
                  <div className="font-head font-bold text-[var(--text)] text-sm">Maha-Nondani Copilot</div>
                  <div className="text-[10px] text-[var(--text-3)]">Context: {mod.short} · Mistral AI</div>
                </div>
              </div>
              <button onClick={() => setOpen(false)} data-testid="copilot-close" className="btn-ghost h-8 w-8 flex items-center justify-center">
                <X size={16} />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto scroll-thin p-4 space-y-4">
              {msgs.length === 0 && (
                <div>
                  <div className="panel p-4 text-sm text-[var(--text-2)] leading-relaxed">
                    Ask me about revenue, risk, fraud, offices, refunds, citizen experience or ASR. I read the live governed data for the <span className="text-[var(--gold)] font-semibold">{mod.short}</span> module.
                  </div>
                  <div className="mt-3 space-y-2">
                    <button data-testid="copilot-summarise" onClick={() => send(`Summarise the ${mod.short} dashboard`)}
                      className="w-full text-left text-xs px-3 py-2 rounded-lg border border-[var(--border)] text-[var(--text-2)] hover:border-[var(--primary)] hover:text-[var(--text)] transition-all">
                      Summarise this dashboard
                    </button>
                    {(playbooks.length ? playbooks : suggestions).map((s, i) => (
                      <button key={i} data-testid={`copilot-suggest-${i}`} onClick={() => send(s)}
                        className="w-full text-left text-xs px-3 py-2 rounded-lg border border-[var(--border)] text-[var(--text-2)] hover:border-[var(--primary)] hover:text-[var(--text)] transition-all">
                        {s}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              {msgs.map((m, i) => (
                <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div className={`max-w-[85%] px-3.5 py-2.5 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap ${m.role === "user" ? "bg-[var(--primary)] text-white rounded-br-sm" : "panel text-[var(--text)] rounded-bl-sm"}`}>
                    {m.text}
                    {m.degraded && <div className="text-[10px] text-[var(--med)] mt-1">degraded mode</div>}
                    {m.refused && <div className="text-[10px] text-[var(--crit)] mt-1">Request refused by guardrails</div>}
                    {(m.model_version || m.uncertainty || m.explanation_ref) && (
                      <div className="text-[10px] text-[var(--text-3)] mt-2 border-t border-[var(--border)] pt-1 font-mono">
                        {m.model_version && <span>model {m.model_version}</span>}
                        {m.uncertainty && <span> · uncertainty {m.uncertainty}</span>}
                        {m.explanation_ref && <span> · {m.explanation_ref}</span>}
                      </div>
                    )}
                    {m.sources?.length > 0 && (
                      <div className="text-[10px] text-[var(--text-3)] mt-2 border-t border-[var(--border)] pt-1">
                        Sources: {m.sources.map((s) => s.id || s.label).join(", ")}
                        {m.confidence != null && ` · confidence ${Math.round(m.confidence * 100)}%`}
                      </div>
                    )}
                    {m.disclaimer && <div className="text-[10px] text-[var(--text-3)] mt-1 italic">{m.disclaimer}</div>}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="flex items-center gap-2 text-[var(--text-3)] text-sm">
                  <Loader2 size={15} className="animate-spin" /> Analysing governed data…
                </div>
              )}
              <div ref={endRef} />
            </div>

            <div className="p-4 border-t border-[var(--border)]">
              <div className="flex items-center gap-2 input-dark px-3 py-2">
                <input value={input} onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && send()}
                  placeholder="Ask the Copilot…" data-testid="copilot-input"
                  className="bg-transparent flex-1 outline-none text-sm text-[var(--text)] placeholder:text-[var(--text-3)]" />
                <button onClick={() => send()} data-testid="copilot-send" disabled={loading}
                  className="btn-primary h-8 w-8 flex items-center justify-center disabled:opacity-50">
                  <Send size={15} />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
