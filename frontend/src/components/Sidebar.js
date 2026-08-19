import React, { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { MODULES, EXECUTIVE_WORKSPACES, DIVISION_WORKSPACES, DISTRICT_WORKSPACES, SRO_WORKSPACES, workspacePath, divisionWorkspacePath, districtWorkspacePath, sroWorkspacePath, isExecutivePath } from "../lib/modules";
import { homePathForRole } from "../lib/homePath";
import { useAuth } from "../context/AuthContext";
import { ShieldCheck, ChevronDown, ChevronRight } from "lucide-react";

export default function Sidebar({ collapsed }) {
  const loc = useLocation();
  const { user } = useAuth();
  const execActive = isExecutivePath(loc.pathname);
  const home = homePathForRole(user?.role);
  const isDig = user?.role === "DIG";
  const isJdr = user?.role === "JDR";
  const isSro = user?.role === "SRO";
  const workspaceItems = isDig ? DIVISION_WORKSPACES : (isJdr ? DISTRICT_WORKSPACES : (isSro ? SRO_WORKSPACES : EXECUTIVE_WORKSPACES));
  const pathForWs = (id) => (isDig ? divisionWorkspacePath(id) : (isJdr ? districtWorkspacePath(id) : (isSro ? sroWorkspacePath(id) : workspacePath(id))));
  // Keep Command Centre workspaces visible in the left nav by default
  const [execOpen, setExecOpen] = useState(true);

  useEffect(() => {
    if (execActive) setExecOpen(true);
  }, [execActive]);

  return (
    <aside className={`hidden md:flex flex-col border-r border-[var(--border)] bg-[var(--surface)] transition-all duration-200 ${collapsed ? "w-20" : "w-72"}`}
      data-testid="sidebar">
      <div className="h-16 flex items-center gap-3 px-5 border-b border-[var(--border)]">
        <div className="h-9 w-9 rounded-lg flex items-center justify-center shrink-0"
          style={{ background: "linear-gradient(135deg,#2E6BE6,#D4AF37)" }}>
          <ShieldCheck size={20} className="text-white" />
        </div>
        {!collapsed && (
          <div className="leading-tight">
            <div className="font-head font-bold text-[var(--text)] text-sm tracking-tight">MAHA-NONDANI AI</div>
            <div className="text-[10px] text-[var(--text-3)] uppercase tracking-wider">IGR · Maharashtra</div>
          </div>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto scroll-thin py-3 px-3 space-y-1" aria-label="Main navigation">
        {!collapsed && <div className="label-xs px-2 mb-2">Intelligence Modules</div>}
        {MODULES.filter((m) => !m.hqOnly || user?.role === "IGR-HQ").map((m) => {
          const Icon = m.icon;
          if (m.key === "executive") {
            const parentActive = execActive;
            return (
              <div key={m.key} data-testid="nav-executive-group">
                <div className={`flex items-center rounded-lg text-sm transition-all border ${parentActive ? "bg-[var(--primary)]/15 text-[var(--text)] border-[var(--primary)]/40" : "text-[var(--text-2)] border-transparent"}`}>
                  <NavLink to={home} data-testid="nav-executive"
                    className="flex flex-1 items-center gap-3 px-3 py-2.5 min-w-0 nav-hover rounded-lg"
                    title={m.label}>
                    <Icon size={16} className={`shrink-0 ${parentActive ? "text-[var(--primary)]" : ""}`} />
                    {!collapsed && <span className="truncate font-medium">{m.short}</span>}
                  </NavLink>
                  {!collapsed && (
                    <button
                      type="button"
                      aria-expanded={execOpen}
                      aria-controls="executive-submenu"
                      data-testid="nav-executive-toggle"
                      className="px-2 py-2.5 text-[var(--text-3)] hover:text-[var(--text)]"
                      onClick={() => setExecOpen((o) => !o)}
                    >
                      {execOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    </button>
                  )}
                </div>
                {!collapsed && execOpen && (
                  <div id="executive-submenu" className="mt-0.5 ml-3 pl-3 border-l border-[var(--border)] space-y-0.5 max-h-[min(70vh,32rem)] overflow-y-auto scroll-thin" role="group" aria-label="Command Centre workspaces">
                    <NavLink to={home} end data-testid="nav-executive-overview"
                      className={({ isActive }) =>
                        `block px-2.5 py-1.5 rounded-md text-[12px] transition-all ${isActive ? "bg-[var(--primary)]/20 text-[var(--text)] font-medium" : "text-[var(--text-3)] nav-hover"}`}>
                      Overview
                    </NavLink>
                    {!isDig && !isJdr && !isSro && (
                      <>
                        <NavLink to="/division" data-testid="nav-division-preview"
                          className={({ isActive }) =>
                            `block px-2.5 py-1.5 rounded-md text-[12px] transition-all ${isActive ? "bg-[var(--primary)]/20 text-[var(--text)] font-medium" : "text-[var(--text-3)] nav-hover"}`}>
                          Division preview
                        </NavLink>
                        <NavLink to="/district" data-testid="nav-district-preview"
                          className={({ isActive }) =>
                            `block px-2.5 py-1.5 rounded-md text-[12px] transition-all ${isActive ? "bg-[var(--primary)]/20 text-[var(--text)] font-medium" : "text-[var(--text-3)] nav-hover"}`}>
                          District preview
                        </NavLink>
                        <NavLink to="/sro" data-testid="nav-sro-preview"
                          className={({ isActive }) =>
                            `block px-2.5 py-1.5 rounded-md text-[12px] transition-all ${isActive ? "bg-[var(--primary)]/20 text-[var(--text)] font-medium" : "text-[var(--text-3)] nav-hover"}`}>
                          SRO preview
                        </NavLink>
                      </>
                    )}
                    {workspaceItems.map((w) => (
                      <NavLink
                        key={w.id}
                        to={pathForWs(w.id)}
                        data-testid={`nav-workspace-${w.id}`}
                        title={w.name}
                        className={({ isActive }) =>
                          `block px-2.5 py-1.5 rounded-md text-[12px] leading-snug transition-all ${isActive ? "bg-[var(--primary)]/20 text-[var(--text)] font-medium" : "text-[var(--text-3)] nav-hover"}`}>
                        {w.short}
                      </NavLink>
                    ))}
                  </div>
                )}
              </div>
            );
          }
          const active = loc.pathname.startsWith(m.path);
          return (
            <NavLink key={m.key} to={m.path} data-testid={`nav-${m.key}`}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all ${active ? "bg-[var(--primary)]/15 text-[var(--text)] border border-[var(--primary)]/40" : "text-[var(--text-2)] nav-hover border border-transparent"}`}>
              <Icon size={16} className={`shrink-0 ${active ? "text-[var(--primary)]" : ""}`} />
              {!collapsed && <span className="truncate font-medium">{m.short}</span>}
            </NavLink>
          );
        })}
      </nav>

      {!collapsed && (
        <div className="p-4 border-t border-[var(--border)]">
          <div className="text-[10px] text-[var(--text-3)] leading-relaxed">Governed AI. Outputs are decision-support leads — not official findings.</div>
        </div>
      )}
    </aside>
  );
}
