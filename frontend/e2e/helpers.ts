/** Subdomínio único por execução — evita colisão com dados de dev (`acme`,
 * `luizbispo`) e com outras execuções de teste, sem precisar de limpeza
 * manual entre runs. Precisa bater com o regex do backend
 * (`erp_saas/apps/tenants/serializers.py`): começa com letra, só
 * minúsculas/dígitos/hífen, 3–63 caracteres, termina com letra/dígito.
 */
export function uniqueSubdomain(prefix = "e2e"): string {
  const suffix = `${Date.now()}${Math.floor(Math.random() * 1000)}`;
  return `${prefix}${suffix}`.toLowerCase();
}

export function tenantUrl(subdomain: string, path = "/"): string {
  return `http://${subdomain}.localhost:5173${path}`;
}
