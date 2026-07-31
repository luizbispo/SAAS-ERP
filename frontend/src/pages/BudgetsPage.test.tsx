import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { BudgetsPage } from "./BudgetsPage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";
import type { Budget, Project, User } from "../types";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../api/client", () => ({
  apiClient: { get: vi.fn(), post: vi.fn() },
}));

function mockUser(role: User["role"], id = 1) {
  vi.mocked(useAuth).mockReturnValue({
    user: {
      id,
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

const sampleProject: Project = {
  id: 1,
  name: "Reforma Alfa",
  description: "",
  status: "IN_PROGRESS",
  start_date: null,
  end_date: null,
  manager: null,
  manager_email: null,
  client: 3,
  client_email: "cliente@acme.com",
  created_by: 1,
  created_at: "",
  updated_at: "",
  members: [],
};

const draftBudget: Budget = {
  id: 10,
  project: 1,
  title: "Orçamento inicial",
  currency: "BRL",
  total_amount: "0.00",
  status: "DRAFT",
  created_by: 1,
  decided_by: null,
  decided_at: null,
  created_at: "",
  updated_at: "",
  items: [],
};

function mockApiGet(overrides: Partial<{ project: Project; budgets: Budget[] }> = {}) {
  const project = overrides.project ?? sampleProject;
  const budgets = overrides.budgets ?? [draftBudget];
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/projects/1/") return Promise.resolve({ data: project });
    if (url === "/projects/1/budgets/") return Promise.resolve({ data: budgets });
    return Promise.reject(new Error(`unexpected GET ${url}`));
  });
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/projects/1/budgets"]}>
      <Routes>
        <Route path="/projects/:projectId/budgets" element={<BudgetsPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("BudgetsPage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.post).mockReset();
  });

  it("lists budgets with status badge and total", async () => {
    mockUser("ENGINEER");
    mockApiGet();

    renderPage();

    expect(await screen.findByText("Orçamento inicial")).toBeInTheDocument();
    expect(screen.getByText("DRAFT")).toBeInTheDocument();
    expect(screen.getByText(/0\.00 BRL/)).toBeInTheDocument();
  });

  it("hides the create button for CLIENT", async () => {
    mockUser("CLIENT", 3);
    mockApiGet();

    renderPage();
    await screen.findByText("Orçamento inicial");
    expect(screen.queryByRole("button", { name: "Novo orçamento" })).not.toBeInTheDocument();
  });

  it("lets an internal user create a budget", async () => {
    mockUser("ENGINEER");
    mockApiGet({ budgets: [] });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: "Novo orçamento" }));
    await user.type(screen.getByLabelText("Título"), "Novo orçamento");
    await user.click(screen.getByRole("button", { name: "Criar orçamento" }));

    expect(apiClient.post).toHaveBeenCalledWith("/projects/1/budgets/", {
      title: "Novo orçamento",
      currency: "BRL",
    });
  });

  it("shows approve/reject for management on a DRAFT budget", async () => {
    mockUser("ADMIN");
    mockApiGet();

    renderPage();
    await screen.findByText("Orçamento inicial");
    expect(screen.getByRole("button", { name: "Aprovar" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Rejeitar" })).toBeInTheDocument();
  });

  it("shows approve/reject for the project's own client", async () => {
    mockUser("CLIENT", 3);
    mockApiGet();

    renderPage();
    await screen.findByText("Orçamento inicial");
    expect(screen.getByRole("button", { name: "Aprovar" })).toBeInTheDocument();
  });

  it("hides approve/reject for a client not linked to the project", async () => {
    mockUser("CLIENT", 99);
    mockApiGet();

    renderPage();
    await screen.findByText("Orçamento inicial");
    expect(screen.queryByRole("button", { name: "Aprovar" })).not.toBeInTheDocument();
  });

  it("approves a budget and refreshes the list", async () => {
    mockUser("ADMIN");
    mockApiGet();
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Orçamento inicial");
    await user.click(screen.getByRole("button", { name: "Aprovar" }));

    expect(apiClient.post).toHaveBeenCalledWith("/projects/1/budgets/10/approve/");
  });
});
