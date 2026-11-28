"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { getMe, getStoredToken, loginUser, logoutUser, registerUser, setStoredToken } from "@/lib/api";

const AuthContext = createContext({
  user: null,
  profile: null,
  loading: true,
  refreshAuth: async () => {},
  login: async () => {},
  register: async () => {},
  logout: async () => {},
});

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshAuth = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      // Still check cookie session via /api/auth/me in case HttpOnly cookie exists
      try {
        const res = await getMe();
        setUser(res.user);
        setProfile(res.profile);
      } catch {
        setUser(null);
        setProfile(null);
      } finally {
        setLoading(false);
      }
      return;
    }

    try {
      const res = await getMe();
      setUser(res.user);
      setProfile(res.profile);
    } catch (err) {
      if (err.status === 401) setStoredToken(null);
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAuth();
  }, [refreshAuth]);

  const login = async (creds) => {
    const res = await loginUser(creds);
    setUser(res.user);
    setProfile(res.profile);
    return res;
  };

  const register = async (payload) => {
    const res = await registerUser(payload);
    setUser(res.user);
    setProfile(res.profile);
    return res;
  };

  const logout = async () => {
    await logoutUser();
    setUser(null);
    setProfile(null);
  };

  return (
    <AuthContext.Provider value={{ user, profile, loading, refreshAuth, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
