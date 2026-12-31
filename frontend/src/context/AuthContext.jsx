import { useState } from "react";
import api from "../services/api";
import { AuthContext } from "./authContextStore";
const STORAGE_KEY = "veloyellow_auth";

function readStoredAuth() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || null;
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

  async function logout() {
    try {
      if (auth?.accessToken) {
        await api.post(
          "/auth/logout",
          {},
          { headers: { Authorization: `Bearer ${auth.accessToken}` } },
        );
      }
    } finally {
      localStorage.removeItem(STORAGE_KEY);
      delete api.defaults.headers.common.Authorization;
      setAuth(null);
    }
  }

  const value = {
    auth,
    isAuthenticated: Boolean(auth?.accessToken),
    login,
    logout,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

