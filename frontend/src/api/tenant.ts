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

/**
 * Extrai o subdomínio do host atual da página (ex.: "acme.localhost" ->
 * "acme"). Usado pela tela de redefinição de senha: o link do e-mail
 * (montado pelo backend a partir do Host da requisição, ver
 * users/services.py) já aponta pro subdomínio certo, então a própria URL
 * da página basta pra saber com qual tenant falar — sem depender do que
 * já estava salvo em localStorage (o link pode ser aberto num navegador
 * novo, ex. convite de usuário).
 */
export function subdomainFromHostname(hostname: string): string {
  return hostname.split(".")[0];
}
