import React, { useEffect, useState } from "react";
import api from "../lib/api";
import { PageHeader, Panel, Loader, Badge } from "../components/kit";
import InsightPack from "../components/InsightPack";
import { useAuth } from "../context/AuthContext";

export default function Profile() {
  const { user } = useAuth();
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ name: "", contact: "", office: "" });
  const [pwd, setPwd] = useState({ current_password: "", new_password: "" });
  const [aadhaar, setAadhaar] = useState({ last4: "", token: "", code: "" });
  const [ux, setUx] = useState({ font_scale: 1, hidden_widgets: [], pinned_widgets: [], kpi_bands: {} });
  const [msg, setMsg] = useState("");

  const load = () => {
    api.get("/admin/profile").then((r) => {
      setProfile(r.data);
      setForm({ name: r.data.name || "", contact: r.data.contact || "", office: r.data.office || "" });
    });
    api.get("/pending/preferences/ux").then((r) => setUx(r.data)).catch(() => {});
  };

  useEffect(() => { load(); }, []);

  useEffect(() => {
    document.documentElement.style.fontSize = `${100 * (ux.font_scale || 1)}%`;
  }, [ux.font_scale]);

  if (!profile) return <Loader label="Loading profile…" />;

  const save = async () => {
    await api.post("/admin/profile", form);
    setMsg("Saved");
    load();
  };

  const changePassword = async () => {
    await api.post("/pending/auth/change-password", pwd);
    setMsg("Password changed");
    setPwd({ current_password: "", new_password: "" });
  };

  const startAadhaar = async () => {
    const { data } = await api.post("/pending/aadhaar/start", { aadhaar_last4: aadhaar.last4 });
    setAadhaar((a) => ({ ...a, token: data.token, code: "" }));
    setMsg(data.message);
  };

  const verifyAadhaar = async () => {
    await api.post("/pending/aadhaar/verify", { token: aadhaar.token, code: aadhaar.code });
    setMsg("Aadhaar verified (sandbox)");
    load();
  };

  const enrollMfa = async () => {
    await api.post("/wave/security/mfa/enroll", { method: "totp" });
    setMsg("MFA enrolled (sandbox). Next login will ask for code 123456.");
    load();
  };

  const ackTour = async () => {
    await api.post("/admin/onboarding/ack");
    setMsg("Onboarding tour acknowledged");
  };

  const ethics = async () => {
    await api.post("/admin/ethics/ack", { version: "ethics-v1" });
    setMsg("Ethics policy acknowledged");
  };

  const saveUx = async () => {
    await api.post("/pending/preferences/ux", ux);
    setMsg("UX preferences saved");
  };

  return (
    <div>
      <PageHeader testid="profile-header" title="My Profile" subtitle={`${user?.email} · ${user?.role} · tenant ${profile.tenant_id}`} />
      {msg && <div className="text-sm text-[var(--low)] mb-3" role="status">{msg}</div>}
      <InsightPack module="profile" data={profile} extra={{ ux }} />
      <div className="grid lg:grid-cols-2 gap-4">
        <Panel title="Contact & jurisdiction">
          <div className="space-y-3">
            <label className="block text-xs text-[var(--text-3)]">Name
              <input className="input-dark w-full mt-1 px-3 py-2 text-sm" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            </label>
            <label className="block text-xs text-[var(--text-3)]">Contact
              <input className="input-dark w-full mt-1 px-3 py-2 text-sm" value={form.contact} onChange={(e) => setForm({ ...form, contact: e.target.value })} />
            </label>
            <label className="block text-xs text-[var(--text-3)]">Office
              <input className="input-dark w-full mt-1 px-3 py-2 text-sm" value={form.office} onChange={(e) => setForm({ ...form, office: e.target.value })} />
            </label>
            <button className="btn-primary px-4 py-2 text-sm" onClick={save}>Save profile</button>
          </div>
        </Panel>
        <Panel title="Security">
          <div className="space-y-2 text-sm">
            <div>MFA: {profile.mfa?.enrolled ? <Badge status="On Track">Enrolled</Badge> : <Badge status="At Risk">Not enrolled</Badge>}</div>
            <button className="btn-ghost text-xs px-3 py-1.5" onClick={enrollMfa}>Enroll MFA (sandbox TOTP)</button>
            <button className="btn-ghost text-xs px-3 py-1.5" onClick={ackTour}>Complete onboarding tour</button>
            <button className="btn-ghost text-xs px-3 py-1.5" onClick={ethics}>Acknowledge ethics policy</button>
            <div className="pt-2 border-t border-[var(--border)] space-y-2">
              <div className="label-xs">Change password</div>
              <input type="password" className="input-dark w-full px-3 py-2 text-sm" placeholder="Current" value={pwd.current_password} onChange={(e) => setPwd({ ...pwd, current_password: e.target.value })} />
              <input type="password" className="input-dark w-full px-3 py-2 text-sm" placeholder="New (10+ mixed)" value={pwd.new_password} onChange={(e) => setPwd({ ...pwd, new_password: e.target.value })} />
              <button className="btn-primary text-xs px-3 py-1.5" onClick={changePassword}>Update password</button>
            </div>
          </div>
        </Panel>
        <Panel title="Aadhaar officer verification (sandbox)">
          <div className="space-y-2 text-sm">
            <input className="input-dark w-full px-3 py-2" placeholder="Last 4 digits" maxLength={4} value={aadhaar.last4} onChange={(e) => setAadhaar({ ...aadhaar, last4: e.target.value })} />
            <button className="btn-ghost text-xs px-3 py-1.5" onClick={startAadhaar}>Send OTP</button>
            {aadhaar.token && (
              <>
                <input className="input-dark w-full px-3 py-2" placeholder="OTP (654321)" value={aadhaar.code} onChange={(e) => setAadhaar({ ...aadhaar, code: e.target.value })} />
                <button className="btn-primary text-xs px-3 py-1.5" onClick={verifyAadhaar}>Verify</button>
              </>
            )}
          </div>
        </Panel>
        <Panel title="Accessibility & personalisation">
          <label className="text-xs block mb-2">Font scale
            <input type="range" min="0.9" max="1.3" step="0.05" className="w-full" value={ux.font_scale}
              onChange={(e) => setUx({ ...ux, font_scale: Number(e.target.value) })} />
          </label>
          <label className="text-xs block mb-2">Hidden widgets (comma)
            <input className="input-dark w-full px-3 py-2 mt-1" value={(ux.hidden_widgets || []).join(",")}
              onChange={(e) => setUx({ ...ux, hidden_widgets: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })} />
          </label>
          <button className="btn-primary text-xs px-3 py-1.5" onClick={saveUx}>Save UX prefs</button>
        </Panel>
        <Panel title="Devices / sessions" className="lg:col-span-2">
          <div className="space-y-2">
            {(profile.devices || []).map((d) => (
              <div key={d.id} className="flex justify-between text-sm border-b border-[var(--border)] py-2">
                <span>{d.name}</span>
                <span className="text-[var(--text-3)]">{d.last_seen?.slice(0, 19)} · {d.trusted ? "trusted" : "session"}</span>
              </div>
            ))}
            {(profile.devices || []).length === 0 && <div className="text-sm text-[var(--text-3)]">No active session records yet.</div>}
          </div>
        </Panel>
      </div>
    </div>
  );
}
