import { defineConfig, devices } from "@playwright/test";

/**
 * Testes E2E "de verdade": rodam contra o stack real (Django + Postgres,
 * não mocado) — o backend precisa estar de pé, junto com Postgres/Redis/
 * MinIO (ver CLAUDE.md, seção "Como rodar localmente"). O Vite dev server
 * do frontend é iniciado automaticamente abaixo (webServer).
 *
 * Cada teste cria seu próprio tenant com subdomínio único (timestamp +
 * random), então os testes não colidem entre si nem com dados de dev
 * (`acme`, `luizbispo` etc.) e podem rodar em paralelo/repetidamente sem
 * limpeza manual.
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: process.env.CI ? "line" : "html",
  timeout: 30_000,
  use: {
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
  webServer: {
    command: "npm run dev -- --port 5173",
    url: "http://localhost:5173",
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  },
});
