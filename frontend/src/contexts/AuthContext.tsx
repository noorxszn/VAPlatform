import React, { createContext, useContext, useEffect, useState } from "react";
import { apiClient } from "@/api/client";
import type { User } from "@/types";

interface AuthContextValue {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("vaplatform_access_token");
    if (!token) {
      setIsLoading(false);
      return;
    }
    apiClient
      .get<User>("/users/me")
      .then((res) => setUser(res.data))
      .catch(() => {
        localStorage.removeItem("vaplatform_access_token");
        localStorage.removeItem("vaplatform_refresh_token");
      })
      .finally(() => setIsLoading(false));
  }, []);

  async function login(email: string, password: string) {
    const res = await apiClient.post("/auth/login", { email, password });
    localStorage.setItem("vaplatform_access_token", res.data.access_token);
    localStorage.setItem("vaplatform_refresh_token", res.data.refresh_token);
    const me = await apiClient.get<User>("/users/me");
    setUser(me.data);
  }

  function logout() {
    localStorage.removeItem("vaplatform_access_token");
    localStorage.removeItem("vaplatform_refresh_token");
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, isLoading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
