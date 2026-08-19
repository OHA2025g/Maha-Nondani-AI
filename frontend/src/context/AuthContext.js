import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import api from "../lib/api";

const AuthCtx = createContext(null);
export const useAuth = () => useContext(AuthCtx);

const IDLE_MS = 8 * 60 * 60 * 1000; // aligns with access token hours

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null); // null = checking, false = anon, obj = user
  const [role, setRole] = useState(null);
  const [previewDivision, setPreviewDivisionState] = useState(localStorage.getItem("mn_preview_division") || "Pune");
  const [previewDistrict, setPreviewDistrictState] = useState(localStorage.getItem("mn_preview_district") || "Pune");
  const [previewOffice, setPreviewOfficeState] = useState(localStorage.getItem("mn_preview_office") || "Haveli No. 1, Pune");
  const [lang, setLang] = useState(localStorage.getItem("mn_lang") || "en");

  const logout = useCallback(() => {
    localStorage.removeItem("mn_token");
    localStorage.removeItem("mn_refresh");
    localStorage.removeItem("mn_perspective");
    localStorage.removeItem("mn_preview_division");
    localStorage.removeItem("mn_preview_district");
    localStorage.removeItem("mn_preview_office");
    setUser(false); setRole(null);
    setPreviewDivisionState("Pune");
    setPreviewDistrictState("Pune");
    setPreviewOfficeState("Haveli No. 1, Pune");
  }, []);

  useEffect(() => {
    const token = localStorage.getItem("mn_token");
    if (!token) { setUser(false); return; }
    api.get("/auth/me")
      .then((r) => {
        setUser(r.data);
        const p = localStorage.getItem("mn_perspective") || r.data.role;
        setRole(p);
        localStorage.setItem("mn_perspective", p);
      })
      .catch((err) => {
        if (err?.response?.status === 429) return;
        localStorage.removeItem("mn_token");
        setUser(false);
      });
  }, []);

  // Idle auto-logout
  useEffect(() => {
    if (!user) return undefined;
    let timer = setTimeout(logout, IDLE_MS);
    const bump = () => {
      clearTimeout(timer);
      timer = setTimeout(logout, IDLE_MS);
    };
    window.addEventListener("mousemove", bump);
    window.addEventListener("keydown", bump);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("mousemove", bump);
      window.removeEventListener("keydown", bump);
    };
  }, [user, logout]);

  const login = async (email, password, mfaCode, mfaToken) => {
    if (mfaToken && mfaCode) {
      const { data } = await api.post("/admin/auth/mfa/verify", { mfa_token: mfaToken, code: mfaCode });
      localStorage.setItem("mn_token", data.token);
      if (data.refresh_token) localStorage.setItem("mn_refresh", data.refresh_token);
      localStorage.setItem("mn_perspective", data.user.role);
      setUser(data.user); setRole(data.user.role);
      return data.user;
    }
    const { data } = await api.post("/auth/login", { email, password });
    if (data.mfa_required) {
      return { mfa_required: true, mfa_token: data.mfa_token, message: data.message };
    }
    localStorage.setItem("mn_token", data.token);
    if (data.refresh_token) localStorage.setItem("mn_refresh", data.refresh_token);
    localStorage.setItem("mn_perspective", data.user.role);
    setUser(data.user); setRole(data.user.role);
    return data.user;
  };

  const register = async (payload) => {
    const { data } = await api.post("/auth/register", payload);
    localStorage.setItem("mn_token", data.token);
    if (data.refresh_token) localStorage.setItem("mn_refresh", data.refresh_token);
    localStorage.setItem("mn_perspective", data.user.role);
    setUser(data.user); setRole(data.user.role);
    return data.user;
  };

  const setPreviewDivision = (d) => {
    const next = d || "Pune";
    setPreviewDivisionState(next);
    localStorage.setItem("mn_preview_division", next);
    window.dispatchEvent(new CustomEvent("mn-preview-division-change", { detail: next }));
  };

  const setPreviewDistrict = (d) => {
    const next = d || "Pune";
    setPreviewDistrictState(next);
    localStorage.setItem("mn_preview_district", next);
    window.dispatchEvent(new CustomEvent("mn-preview-district-change", { detail: next }));
  };

  const setPreviewOffice = (o) => {
    const next = o || "Haveli No. 1, Pune";
    setPreviewOfficeState(next);
    localStorage.setItem("mn_preview_office", next);
    window.dispatchEvent(new CustomEvent("mn-preview-office-change", { detail: next }));
  };

  const setPerspective = (r) => {
    if (user?.role === "IGR-HQ" || r === user?.role) {
      setRole(r);
      localStorage.setItem("mn_perspective", r);
      window.dispatchEvent(new CustomEvent("mn-perspective-change", { detail: r }));
    }
  };

  const setLanguage = (l) => {
    setLang(l);
    localStorage.setItem("mn_lang", l);
  };

  return (
    <AuthCtx.Provider value={{
      user, role, previewDivision, previewDistrict, previewOffice, lang,
      login, register, logout, setPerspective, setPreviewDivision, setPreviewDistrict, setPreviewOffice, setLanguage,
    }}>
      {children}
    </AuthCtx.Provider>
  );
}

export function formatApiErrorDetail(detail) {
  if (detail == null) return "Something went wrong. Please try again.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail.map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e))).filter(Boolean).join(" ");
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
}
