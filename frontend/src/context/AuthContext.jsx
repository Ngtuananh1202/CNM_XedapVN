import { useState } from "react";
import api from "../services/api";
import { AuthContext } from "./authContextStore";

const STORAGE_KEY = "veloyellow_auth";

function readStoredAuth() {
  try {
    const parsed = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (!parsed || (!parsed.accessToken && !parsed.user)) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }) {
  const [auth, setAuth] = useState(readStoredAuth);

  async function login(email, password) {
    const res = await api.post("/auth/login", { email, password });
    const nextAuth = {
      accessToken: res.data.access_token,
      user: res.data.user,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(nextAuth));
    api.defaults.headers.common.Authorization = `Bearer ${nextAuth.accessToken}`;
    setAuth(nextAuth);
    return nextAuth;
  }

  function setOAuthSession(accessToken, user) {
    const nextAuth = { accessToken, user };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(nextAuth));
    api.defaults.headers.common.Authorization = `Bearer ${accessToken}`;
    setAuth(nextAuth);
  }

  async function logout() {
    try {
      await api.post(
        "/auth/logout",
        {},
        auth?.accessToken
          ? { headers: { Authorization: `Bearer ${auth.accessToken}` } }
          : {},
      );
    } finally {
      localStorage.removeItem(STORAGE_KEY);
      delete api.defaults.headers.common.Authorization;
      setAuth(null);
    }
  }

  const value = {
    auth,
    isAuthenticated: Boolean(auth?.accessToken || auth?.user),
    login,
    logout,
    setOAuthSession,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
