import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { apiClient, publicApiClient, registerAuthFailureHandler } from "../api/client";
import { tokenStorage } from "../api/tokens";
import { tenantStorage } from "../api/tenant";
import type { SignupPayload, User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (subdomain: string, email: string, password: string) => Promise<void>;
  signup: (payload: SignupPayload) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchMe = async () => {
    const { data } = await apiClient.get<User>("/users/me/");
    setUser(data);
  };

  useEffect(() => {
    registerAuthFailureHandler(() => setUser(null));

    if (!tokenStorage.getAccess() || !tenantStorage.get()) {
      setLoading(false);
      return;
    }
    fetchMe()
      .catch(() => tokenStorage.clear())
      .finally(() => setLoading(false));
  }, []);

  const login = async (subdomain: string, email: string, password: string) => {
    tenantStorage.set(subdomain);
    const { data } = await apiClient.post<{ access: string; refresh: string }>("/auth/login/", {
      email,
      password,
    });
    tokenStorage.set(data.access, data.refresh);
    await fetchMe();
  };

  const signup = async (payload: SignupPayload) => {
    const { data } = await publicApiClient.post<{ access: string; refresh: string }>(
      "/signup/",
      payload,
    );
    tenantStorage.set(payload.subdomain);
    tokenStorage.set(data.access, data.refresh);
    await fetchMe();
  };

  const logout = () => {
    tokenStorage.clear();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, signup, logout, refreshUser: fetchMe }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth precisa estar dentro de um AuthProvider.");
  return ctx;
}
