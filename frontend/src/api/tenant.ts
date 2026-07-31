const PROTOCOL = import.meta.env.VITE_API_PROTOCOL ?? "http";
const PORT = import.meta.env.VITE_API_PORT ?? "8000";
const BASE_DOMAIN = import.meta.env.VITE_TENANT_BASE_DOMAIN ?? "localhost";

const SUBDOMAIN_KEY = "erp_tenant_subdomain";

export const tenantStorage = {
  get: () => localStorage.getItem(SUBDOMAIN_KEY),
  set: (subdomain: string) => localStorage.setItem(SUBDOMAIN_KEY, subdomain),
  clear: () => localStorage.removeItem(SUBDOMAIN_KEY),
};

export function publicApiBaseUrl(): string {
  return `${PROTOCOL}://${BASE_DOMAIN}:${PORT}/api`;
}

export function tenantApiBaseUrl(subdomain: string): string {
  return `${PROTOCOL}://${subdomain}.${BASE_DOMAIN}:${PORT}/api`;
}

export function currentApiBaseUrl(): string {
  const subdomain = tenantStorage.get();
  return subdomain ? tenantApiBaseUrl(subdomain) : publicApiBaseUrl();
}
