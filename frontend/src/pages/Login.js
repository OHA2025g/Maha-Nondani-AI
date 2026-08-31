import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth, formatApiErrorDetail } from "../context/AuthContext";
import api from "../lib/api";
import { ROLES } from "../lib/modules";
import { homePathForRole } from "../lib/homePath";
import { ShieldCheck, Loader2 } from "lucide-react";
import ThemeToggle from "../components/ThemeToggle";

const DEMO = [
  ["IGR-HQ", "admin@maha-nondani.gov.in", "Admin@1221"],
  ["DIG Pune", "dig@maha-nondani.gov.in", "Dig@123"],
  ["DIG Konkan", "dig.konkan@maha-nondani.gov.in", "Dig@123"],
  ["DIG Nashik", "dig.nashik@maha-nondani.gov.in", "Dig@123"],
  ["DIG CSM", "dig.chhatrapati@maha-nondani.gov.in", "Dig@123"],
  ["DIG Amravati", "dig.amravati@maha-nondani.gov.in", "Dig@123"],
  ["DIG Nagpur", "dig.nagpur@maha-nondani.gov.in", "Dig@123"],
  ["JDR", "jdr@maha-nondani.gov.in", "Jdr@123"],
  ["SRO", "sro@maha-nondani.gov.in", "Sro@123"],
];

export default function Login() {
  const { login, register } = useAuth();
  const nav = useNavigate();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "", role: "SRO", office: "", mfa: "", resetToken: "", newPassword: "" });
  const [mfaToken, setMfaToken] = useState(null);
  const [err, setErr] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setErr(""); setInfo(""); setBusy(true);
    try {
      if (mode === "forgot") {
        const { data } = await api.post("/admin/auth/forgot-password", { email: form.email });
        setInfo(data.message + (data.sandbox_token ? ` Token: ${data.sandbox_token}` : ""));
        if (data.sandbox_token) setForm((f) => ({ ...f, resetToken: data.sandbox_token }));
        setMode("reset");
        return;
      }
      if (mode === "reset") {
        await api.post("/admin/auth/reset-password", { token: form.resetToken, new_password: form.newPassword });
        setInfo("Password reset. Sign in.");
        setMode("login");
        return;
      }
      if (mode === "login") {
        if (mfaToken) {
          const u = await login(form.email, form.password, form.mfa, mfaToken);
          nav(homePathForRole(u?.role));
          return;
        }
        const res = await login(form.email, form.password);
        if (res?.mfa_required) {
          setMfaToken(res.mfa_token);
          setInfo(res.message || "Enter MFA code");
          return;
        }
        nav(homePathForRole(res?.role));
      } else {
        const u = await register(form);
        nav(homePathForRole(u?.role));
      }
    } catch (e) {
      setErr(formatApiErrorDetail(e.response?.data?.detail) || e.message);
    } finally { setBusy(false); }
  };

  const quick = async (email, password) => {
    setForm((f) => ({ ...f, email, password }));
    setErr(""); setInfo(""); setBusy(true);
    try {
      const res = await login(email, password);
      if (res?.mfa_required) {
        setMfaToken(res.mfa_token);
        setInfo(res.message || "Enter MFA code");
        return;
      }
      nav(homePathForRole(res?.role));
    } catch (e) {
      setErr(formatApiErrorDetail(e.response?.data?.detail) || e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen bg-app grid lg:grid-cols-2">
      <div className="hidden lg:flex flex-col justify-between p-12 relative overflow-hidden border-r border-[var(--border)]">
        <div className="absolute inset-0" style={{ background: "radial-gradient(600px 400px at 30% 20%, rgba(46,107,230,0.18), transparent 60%)" }} />
        <div className="relative flex items-center gap-3">
          <div className="h-11 w-11 rounded-xl flex items-center justify-center" style={{ background: "linear-gradient(135deg,#1B4F9C,#B8860B)" }}>
            <ShieldCheck className="text-white" size={24} />
          </div>
          <div>
            <div className="font-head font-bold text-xl text-[var(--text)]">MAHA-NONDANI AI</div>
            <div className="text-xs text-[var(--text-3)] uppercase tracking-wider">Inspector General of Registration</div>
          </div>
        </div>
        <div className="relative">
          <h1 className="font-head text-4xl font-bold text-[var(--text)] leading-tight">Governed statewide<br />decision intelligence.</h1>
          <p className="text-[var(--text-2)] mt-4 max-w-md">A single operating picture for registration, revenue, valuation risk, fraud, office capacity, refunds and citizen experience across Maharashtra.</p>
        </div>
        <div className="relative text-[11px] text-[var(--text-3)]">Government of Maharashtra · Restricted decision-support system</div>
      </div>

      <div className="relative flex items-center justify-center p-6">
        <div className="absolute top-4 right-4"><ThemeToggle /></div>
        <div className="w-full max-w-md">
          <h2 className="font-head text-2xl font-bold text-[var(--text)]">
            {mode === "login" ? "Officer Sign In" : mode === "register" ? "Register Officer" : mode === "forgot" ? "Forgot password" : "Reset password"}
          </h2>
          <form onSubmit={submit} className="mt-6 space-y-3" data-testid="auth-form">
            {mode === "register" && (
              <input className="input-dark w-full px-3 py-2.5 text-sm" placeholder="Full name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            )}
            {(mode === "login" || mode === "register" || mode === "forgot") && (
              <input className="input-dark w-full px-3 py-2.5 text-sm" placeholder="Email" type="email" autoComplete="username" data-testid="login-email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
            )}
            {(mode === "login" || mode === "register") && !mfaToken && (
              <input className="input-dark w-full px-3 py-2.5 text-sm" placeholder="Password (HQ demo: Admin@1221)" type="password" autoComplete="current-password" data-testid="login-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
            )}
            {mfaToken && mode === "login" && (
              <input className="input-dark w-full px-3 py-2.5 text-sm" placeholder="MFA code (sandbox: 123456)" value={form.mfa} onChange={(e) => setForm({ ...form, mfa: e.target.value })} required />
            )}
            {mode === "reset" && (
              <>
                <input className="input-dark w-full px-3 py-2.5 text-sm" placeholder="Reset token" value={form.resetToken} onChange={(e) => setForm({ ...form, resetToken: e.target.value })} required />
                <input className="input-dark w-full px-3 py-2.5 text-sm" placeholder="New password" type="password" value={form.newPassword} onChange={(e) => setForm({ ...form, newPassword: e.target.value })} required />
              </>
            )}
            {mode === "register" && (
              <div className="grid grid-cols-2 gap-3">
                <select className="input-dark w-full px-3 py-2.5 text-sm" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                  {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
                <input className="input-dark w-full px-3 py-2.5 text-sm" placeholder="Office" value={form.office} onChange={(e) => setForm({ ...form, office: e.target.value })} />
              </div>
            )}
            {err && <div className="text-sm text-[var(--crit)] bg-[var(--crit)]/10 border border-[var(--crit)]/30 rounded-lg px-3 py-2">{err}</div>}
            {info && <div className="text-sm text-[var(--primary)] bg-[var(--primary)]/10 border border-[var(--primary)]/30 rounded-lg px-3 py-2">{info}</div>}
            <button type="submit" disabled={busy} className="btn-primary w-full py-2.5 flex items-center justify-center gap-2 disabled:opacity-60">
              {busy && <Loader2 size={16} className="animate-spin" />}
              {mode === "login" ? (mfaToken ? "Verify MFA" : "Sign In") : mode === "register" ? "Create Account" : mode === "forgot" ? "Send reset" : "Reset password"}
            </button>
          </form>
          <div className="flex flex-wrap gap-3 mt-4 text-sm text-[var(--text-2)]">
            {mode === "login" && <button type="button" onClick={() => setMode("forgot")}>Forgot password?</button>}
            <button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setMfaToken(null); setErr(""); }}>{mode === "login" ? "Register →" : "Sign in →"}</button>
          </div>
          {mode === "login" && !mfaToken && (
            <div className="mt-6">
              <div className="label-xs mb-2">Quick demo login</div>
              <div className="grid grid-cols-2 gap-2">
                {DEMO.map(([role, email, pw]) => (
                  <button type="button" key={role} onClick={() => quick(email, pw)} disabled={busy} className="btn-ghost text-left px-3 py-2 text-xs disabled:opacity-60">
                    <div className="font-semibold text-[var(--gold)]">{role}</div>
                    <div className="text-[var(--text-3)] truncate">{email}</div>
                    <div className="text-[var(--text-3)] font-mono">{pw}</div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
