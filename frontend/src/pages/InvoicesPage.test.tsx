import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { InvoicesPage } from "./InvoicesPage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";
import type { Budget, Invoice, User } from "../types";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../api/client", () => ({
  apiClient: { get: vi.fn(), post: vi.fn() },
}));

function mockUser(role: User["role"]) {
  vi.mocked(useAuth).mockReturnValue({
    user: {
      id: 1,
      email: "user@acme.com",
      full_name: "Test User",
      role,
      is_active: true,
      created_at: "",
      updated_at: "",
    },
    loading: false,
    login: vi.fn(),
    signup: vi.fn(),
    logout: vi.fn(),
    refreshUser: vi.fn(),
  });
}

const approvedBudget: Budget = {
  id: 10,
  project: 1,
  title: "Orçamento inicial",
  currency: "BRL",
  total_amount: "6000.00",
  status: "APPROVED",
  created_by: 1,
  decided_by: 1,
  decided_at: "",
  created_at: "",
  updated_at: "",
  items: [],
};

const draftBudget: Budget = { ...approvedBudget, status: "DRAFT" };

const paidInvoice: Invoice = {
  id: 20,
  budget: 10,
  project_name: "Reforma Alfa",
  issue_date: "2026-07-31",
  due_date: "2026-08-30",
  amount: "6000.00",
  currency: "BRL",
  status: "PAID",
  stripe_invoice_id: "",
  stripe_hosted_invoice_url: "",
  created_by: 1,
  created_at: "",
  updated_at: "",
};

const pendingInvoice: Invoice = { ...paidInvoice, id: 21, status: "PENDING" };

function mockApiGet(overrides: Partial<{ budget: Budget; invoices: Invoice[] }> = {}) {
  const budget = overrides.budget ?? approvedBudget;
  const invoices = overrides.invoices ?? [];
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/projects/1/budgets/10/") return Promise.resolve({ data: budget });
    if (url === "/budgets/10/invoices/") return Promise.resolve({ data: invoices });
    return Promise.reject(new Error(`unexpected GET ${url}`));
  });
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/projects/1/budgets/10/invoices"]}>
      <Routes>
        <Route
          path="/projects/:projectId/budgets/:budgetId/invoices"
          element={<InvoicesPage />}
        />
      </Routes>
    </MemoryRouter>,
  );
}

describe("InvoicesPage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.post).mockReset();
  });

  it("lists invoices for the budget", async () => {
    mockUser("ADMIN");
    mockApiGet({ invoices: [paidInvoice] });

    renderPage();

    expect(await screen.findByText("PAID")).toBeInTheDocument();
    expect(screen.getByText(/6000\.00 BRL/)).toBeInTheDocument();
  });

  it("shows an empty state with no invoices", async () => {
    mockUser("ADMIN");
    mockApiGet();

    renderPage();
    expect(await screen.findByText("Nenhuma fatura encontrada.")).toBeInTheDocument();
  });

  it("lets management create an invoice when the budget is approved", async () => {
    mockUser("ADMIN");
    mockApiGet();
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: "Nova fatura" }));
    await user.type(screen.getByLabelText("Data de emissão"), "2026-07-31");
    await user.type(screen.getByLabelText("Data de vencimento"), "2026-08-30");
    await user.click(screen.getByRole("button", { name: "Emitir fatura" }));

    expect(apiClient.post).toHaveBeenCalledWith("/budgets/10/invoices/", {
      issue_date: "2026-07-31",
      due_date: "2026-08-30",
      amount: undefined,
    });
  });

  it("hides the create button and shows a hint when the budget isn't approved", async () => {
    mockUser("ADMIN");
    mockApiGet({ budget: draftBudget });

    renderPage();
    await screen.findByText("Nenhuma fatura encontrada.");
    expect(screen.queryByRole("button", { name: "Nova fatura" })).not.toBeInTheDocument();
    expect(screen.getByText(/Só é possível emitir fatura/)).toBeInTheDocument();
  });

  it("hides the create button for non-management even when approved", async () => {
    mockUser("ENGINEER");
    mockApiGet();

    renderPage();
    await screen.findByText("Nenhuma fatura encontrada.");
    expect(screen.queryByRole("button", { name: "Nova fatura" })).not.toBeInTheDocument();
  });

  it("lets management mark a pending invoice as paid", async () => {
    mockUser("ADMIN");
    mockApiGet({ invoices: [pendingInvoice] });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();
    await screen.findByText("PENDING");
    await user.click(screen.getByRole("button", { name: "Marcar como paga" }));

    expect(apiClient.post).toHaveBeenCalledWith("/budgets/10/invoices/21/mark-paid/");
  });

  it("hides mark-paid/cancel actions for a PAID invoice", async () => {
    mockUser("ADMIN");
    mockApiGet({ invoices: [paidInvoice] });

    renderPage();
    await screen.findByText("PAID");
    expect(screen.queryByRole("button", { name: "Marcar como paga" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Cancelar" })).not.toBeInTheDocument();
  });
});
