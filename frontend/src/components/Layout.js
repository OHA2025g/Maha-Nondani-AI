import React, { useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";
import Topbar from "./Topbar";
import Copilot from "./Copilot";
import { DrillProvider, useDrill } from "../lib/drillContext";
import DrillInspector from "./DrillInspector";

function Shell({ collapsed, setCollapsed }) {
  const drill = useDrill();
  return (
    <div className="flex h-screen overflow-hidden bg-app">
      <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:top-2 focus:left-2 focus:bg-[var(--primary)] focus:text-white focus:px-3 focus:py-2 focus:rounded">
        Skip to main content
      </a>
      <Sidebar collapsed={collapsed} />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Topbar onToggleSidebar={() => setCollapsed((c) => !c)} />
        <main
          id="main-content"
          className={`flex-1 overflow-y-auto scroll-thin p-4 md:p-8 ${drill.active ? "md:pr-[28rem]" : ""}`}
          data-testid="main-content"
          tabIndex={-1}
        >
          <Outlet />
        </main>
      </div>
      <Copilot />
      <DrillInspector />
    </div>
  );
}

export default function Layout() {
  const [collapsed, setCollapsed] = useState(false);
  return (
    <DrillProvider>
      <Shell collapsed={collapsed} setCollapsed={setCollapsed} />
    </DrillProvider>
  );
}
