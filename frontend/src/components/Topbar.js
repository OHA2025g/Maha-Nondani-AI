import React, { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { ROLES, IGR_DIVISIONS, IGR_DISTRICTS, defaultSroOffice } from "../lib/modules";
import { Menu, ChevronDown, LogOut, Circle, Search, Bell } from "lucide-react";
import ThemeToggle from "./ThemeToggle";
import api from "../lib/api";
import { Link, useNavigate } from "react-router-dom";

export default function Topbar({ onToggleSidebar }) {
  const { user, role, previewDivision, previewDistrict, setPerspective, setPreviewDivision, setPreviewDistrict, setPreviewOffice, logout, lang, setLanguage } = useAuth();
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const [searchQ, setSearchQ] = useState("");
  const [hits, setHits] = useState([]);
  const [notes, setNotes] = useState([]);
  const [unread, setUnread] = useState(0);
  const [banner, setBanner] = useState(null);
  const isHQ = user?.role === "IGR-HQ";

  useEffect(() => {
    api.get("/notifications").then((r) => {
      setNotes(r.data.notifications || []);
      setUnread(r.data.unread || 0);
    }).catch(() => {});
    api.get("/admin/flags").then((r) => setBanner(r.data.maintenance_banner)).catch(() => {});
  }, [role]);

  useEffect(() => {
    if (searchQ.trim().length < 2) { setHits([]); return undefined; }
    const t = setTimeout(() => {
      api.get(`/platform/search?q=${encodeURIComponent(searchQ)}`)
        .then((r) => setHits(r.data.hits || []))
        .catch(() => setHits([]));
    }, 250);
    return () => clearTimeout(t);
  }, [searchQ]);

  return (
    <>
    {banner && (
      <div className="bg-[var(--med)]/20 text-[var(--med)] text-xs text-center py-1.5 border-b border-[var(--border)]" data-testid="maintenance-banner">
        {banner}
      </div>
    )}
    <header className="h-16 border-b border-[var(--border)] bg-[var(--surface)]/80 backdrop-blur-md flex items-center justify-between px-4 md:px-6 sticky top-0 z-30"
      data-testid="topbar">
      <div className="flex items-center gap-3">
        <button onClick={onToggleSidebar} data-testid="toggle-sidebar" className="btn-ghost h-9 w-9 flex items-center justify-center">
          <Menu size={18} />
        </button>
        <div className="hidden lg:block relative">
          <div className="flex items-center gap-2 input-dark px-3 h-9 w-72">
            <Search size={15} className="text-[var(--text-3)]" />
            <input placeholder="Search districts, SROs, cases…" data-testid="global-search"
              value={searchQ} onChange={(e) => setSearchQ(e.target.value)}
              className="bg-transparent text-sm w-full outline-none text-[var(--text)] placeholder:text-[var(--text-3)]" />
          </div>
          {hits.length > 0 && (
            <div className="absolute top-10 left-0 w-96 panel panel-hi p-2 z-50 bg-[var(--surface)] max-h-72 overflow-auto">
              {hits.map((h, i) => (
                <Link key={i} to={h.path || "/"} onClick={() => { setSearchQ(""); setHits([]); }}
                  className="block px-2 py-1.5 rounded text-sm nav-hover">
                  <div className="font-medium text-[var(--text)]">{h.title}</div>
                  <div className="text-[10px] text-[var(--text-3)]">{h.type} · {h.subtitle}</div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden sm:flex items-center gap-2 text-[11px] text-[var(--text-2)] font-mono">
          <Circle size={8} className="text-[var(--low)] fill-[var(--low)] pulse-dot" /> LIVE · FY 2025-26
        </div>

        <select className="btn-ghost h-9 px-2 text-xs" value={lang} onChange={(e) => setLanguage(e.target.value)} data-testid="lang-switch"
          aria-label="Language">
          <option value="en">EN</option>
          <option value="mr">MR</option>
          <option value="hi">HI</option>
        </select>

        <ThemeToggle />

        <div className="relative">
          <button className="btn-ghost h-9 w-9 flex items-center justify-center relative" data-testid="notif-bell"
            onClick={() => setBellOpen((o) => !o)}>
            <Bell size={16} />
            {unread > 0 && <span className="absolute top-1 right-1 h-2 w-2 rounded-full bg-[var(--crit)]" />}
          </button>
          {bellOpen && (
            <div className="absolute right-0 mt-2 w-80 panel panel-hi p-2 z-40 bg-[var(--surface)] max-h-80 overflow-auto">
              <div className="flex items-center justify-between px-2 py-1">
                <span className="label-xs">Notifications</span>
                <button className="text-[10px] text-[var(--primary)]" onClick={() => api.post("/notifications/read-all").then(() => setUnread(0))}>Mark all read</button>
              </div>
              {notes.length === 0 && <div className="text-xs text-[var(--text-3)] px-2 py-3">No notifications</div>}
              {notes.map((n) => (
                <div key={n.id} className="px-2 py-2 border-b border-[var(--border)]/50 text-xs">
                  <div className="font-semibold text-[var(--text)]">{n.title}</div>
                  <div className="text-[var(--text-3)]">{n.body}</div>
                </div>
              ))}
              <Link to="/work" className="block text-center text-xs text-[var(--primary)] py-2" onClick={() => setBellOpen(false)}>Open work queue</Link>
            </div>
          )}
        </div>

        <div className="relative">
          <button data-testid="role-switch" onClick={() => setOpen((o) => !o)}
            className="btn-ghost h-9 px-3 flex items-center gap-2 text-xs">
            <span className="text-[var(--text-3)]">Perspective:</span>
            <span className="font-semibold text-[var(--gold)]">
              {role}
              {isHQ && role === "DIG" && previewDivision ? ` · ${previewDivision}` : ""}
              {isHQ && (role === "JDR" || role === "SRO") && previewDistrict ? ` · ${previewDistrict}` : ""}
            </span>
            <ChevronDown size={14} />
          </button>
          {open && (
            <div className="absolute right-0 mt-2 w-64 panel panel-hi p-2 z-40 bg-[var(--surface)] max-h-[28rem] overflow-auto">
              <div className="label-xs px-2 py-1">Switch role view</div>
              {ROLES.map((r) => (
                <button key={r} data-testid={`role-opt-${r}`}
                  disabled={!isHQ && r !== user?.role}
                  onClick={() => {
                    if (!(isHQ || r === user?.role)) return;
                    setPerspective(r);
                    setOpen(false);
                    if (isHQ && r === "DIG") nav(`/division?division=${encodeURIComponent(previewDivision || "Pune")}`);
                    if (isHQ && r === "JDR") {
                      setPreviewDistrict(previewDistrict || "Pune");
                      nav(`/district?district=${encodeURIComponent(previewDistrict || "Pune")}`);
                    }
                    if (isHQ && r === "SRO") {
                      const dist = previewDistrict || "Pune";
                      const office = previewOffice || defaultSroOffice(dist);
                      setPreviewDistrict(dist);
                      setPreviewOffice(office);
                      nav(`/sro?district=${encodeURIComponent(dist)}&office=${encodeURIComponent(office)}`);
                    }
                    if (isHQ && r === "IGR-HQ") nav("/");
                  }}
                  className={`w-full text-left px-2 py-1.5 rounded-md text-sm ${role === r ? "text-[var(--text)] bg-[var(--primary)]/15" : "text-[var(--text-2)] nav-hover"} ${!isHQ && r !== user?.role ? "opacity-40 cursor-not-allowed" : ""}`}>
                  {r}
                </button>
              ))}
              {isHQ && role === "DIG" && (
                <div className="mt-1 pt-1 border-t border-[var(--border)]">
                  <div className="label-xs px-2 py-1">Preview division</div>
                  {IGR_DIVISIONS.map((d) => (
                    <button
                      key={d}
                      type="button"
                      data-testid={`preview-div-${d}`}
                      onClick={() => {
                        setPreviewDivision(d);
                        setPerspective("DIG");
                        setOpen(false);
                        nav(`/division?division=${encodeURIComponent(d)}`);
                      }}
                      className={`w-full text-left px-2 py-1.5 rounded-md text-xs ${previewDivision === d ? "text-[var(--text)] bg-[var(--primary)]/15" : "text-[var(--text-2)] nav-hover"}`}
                    >
                      {d}
                    </button>
                  ))}
                </div>
              )}
              {isHQ && (role === "JDR" || role === "SRO") && (
                <div className="mt-1 pt-1 border-t border-[var(--border)]">
                  <div className="label-xs px-2 py-1">Preview district</div>
                  <select
                    className="w-full btn-ghost text-xs px-2 py-1.5"
                    data-testid="preview-district"
                    value={previewDistrict || "Pune"}
                    onChange={(e) => {
                      const d = e.target.value;
                      setPreviewDistrict(d);
                      if (role === "SRO") setPreviewOffice(defaultSroOffice(d));
                      setPerspective(role);
                      if (role === "JDR") nav(`/district?district=${encodeURIComponent(d)}`);
                      if (role === "SRO") {
                        const office = defaultSroOffice(d);
                        setPreviewOffice(office);
                        nav(`/sro?district=${encodeURIComponent(d)}&office=${encodeURIComponent(office)}`);
                      }
                    }}
                  >
                    {IGR_DISTRICTS.map((d) => <option key={d} value={d}>{d}</option>)}
                  </select>
                </div>
              )}
              {!isHQ && <div className="text-[10px] text-[var(--text-3)] px-2 pt-1">Only IGR-HQ can switch perspectives.</div>}
              {isHQ && (
                <>
                  <Link to={`/division?division=${encodeURIComponent(previewDivision || "Pune")}`} data-testid="preview-division" className="block px-2 py-1.5 text-xs text-[var(--primary)]" onClick={() => setOpen(false)}>
                    Open Division Command Centre
                  </Link>
                  <Link to={`/district?district=${encodeURIComponent(previewDistrict || "Pune")}`} data-testid="preview-district-home" className="block px-2 py-1.5 text-xs text-[var(--primary)]" onClick={() => setOpen(false)}>
                    Open District Command Centre
                  </Link>
                  <Link to={`/sro?district=${encodeURIComponent(previewDistrict || "Pune")}&office=${encodeURIComponent(previewOffice || defaultSroOffice(previewDistrict || "Pune"))}`} data-testid="preview-sro-home" className="block px-2 py-1.5 text-xs text-[var(--primary)]" onClick={() => setOpen(false)}>
                    Open SRO Command Centre
                  </Link>
                </>
              )}
            </div>
          )}
        </div>

        <div className="flex items-center gap-2 pl-3 border-l border-[var(--border)]">
          <Link to="/profile" className="h-8 w-8 rounded-full flex items-center justify-center text-white text-xs font-bold"
            style={{ background: "linear-gradient(135deg,#1B4F9C,#2E6BE6)" }} title="Profile">
            {user?.name?.[0] || "U"}
          </Link>
          <div className="hidden md:block leading-tight">
            <div className="text-xs font-semibold text-[var(--text)]">{user?.name}</div>
            <div className="text-[10px] text-[var(--text-3)]">{user?.office || user?.role}</div>
          </div>
          <button onClick={logout} data-testid="logout-btn" className="btn-ghost h-9 w-9 flex items-center justify-center ml-1">
            <LogOut size={15} />
          </button>
        </div>
      </div>
    </header>
    </>
  );
}
