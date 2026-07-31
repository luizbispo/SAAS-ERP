import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { tokenStorage } from "./tokens";
import { currentApiBaseUrl, publicApiBaseUrl } from "./tenant";

// Cliente autenticado, sempre falando com o schema do tenant atual
// (subdomínio salvo em tenantStorage) — baseURL é resolvida a cada
// requisição porque o tenant pode mudar entre login/signup/logout.
export const apiClient = axios.create();

// Cliente sem autenticação, sempre falando com o schema público —
// usado só pelo onboarding (POST /signup/), que ainda não tem tenant.
export const publicApiClient = axios.create({ baseURL: publicApiBaseUrl() });

let onAuthFailure: (() => void) | null = null;
export function registerAuthFailureHandler(handler: () => void) {
  onAuthFailure = handler;
}

apiClient.interceptors.request.use((config) => {
  config.baseURL = currentApiBaseUrl();
  const access = tokenStorage.getAccess();
  if (access) {
    config.headers.Authorization = `Bearer ${access}`;
  }
  return config;
});

let refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  const refresh = tokenStorage.getRefresh();
  if (!refresh) throw new Error("Sem refresh token disponível.");

  const { data } = await axios.post<{ access: string }>(
    `${currentApiBaseUrl()}/auth/refresh/`,
    { refresh },
  );
  tokenStorage.setAccess(data.access);
  return data.access;
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;

    if (error.response?.status !== 401 || !original || original._retry) {
      throw error;
    }
    if (original.url?.includes("/auth/refresh/") || original.url?.includes("/auth/login/")) {
      throw error;
    }

    original._retry = true;
    try {
      refreshPromise ??= refreshAccessToken().finally(() => {
        refreshPromise = null;
      });
      const access = await refreshPromise;
      original.headers.Authorization = `Bearer ${access}`;
      return apiClient(original);
    } catch (refreshError) {
      tokenStorage.clear();
      onAuthFailure?.();
      throw refreshError;
    }
  },
);
