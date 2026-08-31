import React from "react";
import { Link, useLocation } from "react-router-dom";
import { CJ_MODULE_HREF, CJ_MODULE_NAV_ORDER, CJ_MODULES_META } from "../../lib/cjModuleQuery";

function navActive(pathname, moduleId) {
  const href = CJ_MODULE_HREF[moduleId];
  if (moduleId === "M1") return pathname === "/citizen";
  if (pathname === href) return true;
  if (moduleId === "M2" || moduleId === "M3") {
    return pathname === `/citizen-journey/module/${moduleId}`;
  }
  // Legacy module dashboard URLs should still highlight the experience nav item.
  if (pathname === `/citizen-journey/module/${moduleId}`) return true;
  return pathname.startsWith(`${href}/`) || pathname === href;
}

export default function CjModuleNav({ className = "" }) {
  const { pathname } = useLocation();

  return (
    <nav
      className={`flex flex-wrap items-center gap-x-3 gap-y-2 py-3 mb-4 border-b border-[var(--border)] ${className}`}
      data-testid="cj-module-nav"
      aria-label="Citizen journey module navigation"
    >
      {CJ_MODULE_NAV_ORDER.map((moduleId) => {
        const meta = CJ_MODULES_META[moduleId];
        const href = CJ_MODULE_HREF[moduleId];
        const active = navActive(pathname, moduleId);
        return (
          <Link
            key={moduleId}
            to={href}
            data-testid={`cj-nav-${moduleId}`}
            className={`text-sm whitespace-nowrap transition-colors ${
              active
                ? "text-[var(--primary)] font-medium underline underline-offset-4"
                : "text-[var(--text-2)] hover:text-[var(--primary)] hover:underline"
            }`}
          >
            {meta.short} ({moduleId})
          </Link>
        );
      })}
      <Link
        to="/citizen-journey/registry"
        data-testid="cj-registry-link"
        className={`text-sm whitespace-nowrap ml-auto ${
          pathname === "/citizen-journey/registry"
            ? "text-[var(--primary)] font-medium underline underline-offset-4"
            : "text-[var(--text-3)] hover:text-[var(--primary)] hover:underline"
        }`}
      >
        KPI Registry (62)
      </Link>
    </nav>
  );
}
