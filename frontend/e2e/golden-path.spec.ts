import { test, expect, type Page } from "@playwright/test";
import { uniqueSubdomain } from "./helpers";

/**
 * Cobre o caminho feliz de ponta a ponta, contra o backend real (não
 * mocado): cadastro de escritório -> projeto -> documento -> orçamento
 * aprovado -> fatura paga -> horas lançadas -> edição de perfil ->
 * logout/login. Os testes sequenciais compartilham o mesmo tenant
 * (criado uma vez no primeiro teste) porque simulam uma sessão de
 * trabalho contínua, não casos isolados.
 *
 * A SPA roda numa origem só (http://localhost:5173) independente de
 * quantos tenants existam — o subdomínio é só um valor de formulário
 * (login/signup) guardado em localStorage, não faz parte da URL do
 * frontend. Só o link de redefinição de senha (fora do escopo deste
 * teste) é que depende do hostname da página — ver ResetPasswordPage.
 */
const BASE_URL = "http://localhost:5173";

test.describe.configure({ mode: "serial" });

test.describe("caminho feliz completo", () => {
  const subdomain = uniqueSubdomain();
  const adminEmail = `admin@${subdomain}.com`;
  const password = "SenhaForte123!";
  let projectUrl = "";
  let budgetDetailUrl = "";

  // A auth fica em localStorage (JWT), não em cookie — a fixture `page`
  // padrão do Playwright cria um contexto/storage novo a cada `test()`,
  // então a sessão não sobreviveria de um teste pro outro. Como os testes
  // aqui simulam uma sessão de trabalho contínua (mode: "serial"), usamos
  // uma única `page` compartilhada em vez da fixture.
  let page: Page;

  test.beforeAll(async ({ browser }) => {
    page = await browser.newPage();
  });

  test.afterAll(async () => {
    await page.close();
  });

  test("cadastro de escritório cria o tenant e loga como ADMIN", async () => {
    await page.goto(`${BASE_URL}/signup`);

    await page.getByLabel("Nome do escritório").fill("Escritório E2E");
    await page.getByLabel("Subdomínio").fill(subdomain);
    await page.getByLabel("Seu nome completo").fill("Admin E2E");
    await page.getByLabel("Seu e-mail").fill(adminEmail);
    await page.getByLabel("Senha", { exact: true }).fill(password);
    await page.getByLabel("Confirmar senha").fill(password);
    await page.getByRole("button", { name: "Criar escritório" }).click();

    await expect(page.getByRole("heading", { name: "Projetos" })).toBeVisible();
    await expect(page.getByRole("button", { name: "Novo projeto" })).toBeVisible();
    await expect(page).toHaveURL(`${BASE_URL}/`);
  });

  test("cria um projeto", async () => {
    await page.goto(`${BASE_URL}/`);

    await page.getByRole("button", { name: "Novo projeto" }).click();
    await page.getByLabel("Nome").fill("Reforma E2E");
    await page.getByLabel("Descrição").fill("Projeto criado pelo teste E2E");
    await page.getByRole("button", { name: "Criar projeto" }).click();

    const projectLink = page.getByRole("link", { name: /Reforma E2E/ });
    await expect(projectLink).toBeVisible();
    await projectLink.click();

    await expect(page.getByRole("heading", { name: "Reforma E2E" })).toBeVisible();
    projectUrl = page.url();
  });

  test("cria um documento e envia uma versão", async () => {
    await page.goto(`${projectUrl}/documents`);

    await page.getByRole("button", { name: "Novo documento" }).click();
    await page.getByLabel("Título").fill("Planta baixa E2E");
    await page.getByRole("button", { name: "Criar documento" }).click();

    await expect(page.getByText("Planta baixa E2E")).toBeVisible();

    await page.getByRole("button", { name: "Ver versões" }).click();
    await page.setInputFiles('input[type="file"]', {
      name: "planta.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("conteudo de teste e2e"),
    });
    await page.getByRole("button", { name: "Enviar nova versão" }).click();

    await expect(page.getByText(/v1 —/).first()).toBeVisible();
  });

  test("cria um orçamento, adiciona item e aprova", async () => {
    await page.goto(`${projectUrl}/budgets`);

    await page.getByRole("button", { name: "Novo orçamento" }).click();
    await page.getByLabel("Título").fill("Orçamento E2E");
    await page.getByRole("button", { name: "Criar orçamento" }).click();

    const budgetLink = page.getByRole("link", { name: /Orçamento E2E/ });
    await expect(budgetLink).toBeVisible();
    await budgetLink.click();
    budgetDetailUrl = page.url();

    await page.getByPlaceholder("Descrição").fill("Levantamento topográfico");
    await page.getByPlaceholder("Quantidade").fill("10");
    await page.getByPlaceholder("Preço unitário").fill("200");
    await page.getByRole("button", { name: "Adicionar item" }).click();

    await expect(page.getByRole("cell", { name: "2000.00", exact: true })).toBeVisible();

    await page.getByRole("button", { name: "Aprovar" }).click();
    await expect(page.getByText("APPROVED")).toBeVisible();
  });

  test("emite uma fatura e marca como paga", async () => {
    await page.goto(budgetDetailUrl);
    await page.getByRole("button", { name: "Ver faturas" }).click();

    await page.getByRole("button", { name: "Nova fatura" }).click();
    await page.getByLabel("Data de emissão").fill("2026-08-05");
    await page.getByLabel("Data de vencimento").fill("2026-09-05");
    await page.getByRole("button", { name: "Emitir fatura" }).click();

    await expect(page.getByText("2000.00 BRL")).toBeVisible();
    await expect(page.getByText("PENDING")).toBeVisible();

    await page.getByRole("button", { name: "Marcar como paga" }).click();
    await expect(page.getByText("PAID")).toBeVisible();
  });

  test("lança horas e aparece no resumo", async () => {
    await page.goto(`${projectUrl}/timesheets`);

    await page.locator('input[type="date"]').fill("2026-08-05");
    await page.getByPlaceholder("Horas").fill("4.5");
    await page.getByPlaceholder("Descrição (opcional)").fill("Trabalho de campo E2E");
    await page.getByRole("button", { name: "Lançar horas" }).click();

    await expect(page.getByText(/Trabalho de campo E2E/)).toBeVisible();
    await expect(page.getByText("4.50").first()).toBeVisible();
  });

  test("edita o perfil, faz logout e loga de novo", async () => {
    await page.goto(`${BASE_URL}/profile`);

    const nameInput = page.getByLabel("Nome completo");
    await nameInput.fill("Admin E2E Editado");
    await page.getByRole("button", { name: "Salvar" }).click();
    await expect(page.getByText("Dados atualizados.")).toBeVisible();
    await expect(page.getByText(/Admin E2E Editado/)).toBeVisible();

    await page.getByRole("button", { name: "Sair" }).click();
    await expect(page).toHaveURL(`${BASE_URL}/login`);

    await page.getByPlaceholder("ex: acme").fill(subdomain);
    await page.getByLabel("E-mail").fill(adminEmail);
    await page.getByLabel("Senha").fill(password);
    await page.getByRole("button", { name: "Entrar" }).click();

    await expect(page.getByRole("heading", { name: "Projetos" })).toBeVisible();
    await expect(page.getByText(/Admin E2E Editado/)).toBeVisible();
  });
});
