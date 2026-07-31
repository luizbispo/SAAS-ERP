import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProjectsListPage } from "./ProjectsListPage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../api/client", () => ({
  apiClient: { get: vi.fn(), post: vi.fn() },
}));

function mockUser(role: "ADMIN" | "ENGINEER" | "CLIENT") {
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

function renderPage() {
  return render(
    <MemoryRouter>
      <ProjectsListPage />
    </MemoryRouter>,
  );
}

describe("ProjectsListPage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.post).mockReset();
  });

  it("lists projects returned by the API", async () => {
    mockUser("ENGINEER");
    vi.mocked(apiClient.get).mockResolvedValueOnce({
      data: [
        { id: 1, name: "Reforma Alfa", status: "IN_PROGRESS", manager_email: "gerente@acme.com" },
      ],
    });

    renderPage();

    expect(await screen.findByText("Reforma Alfa")).toBeInTheDocument();
    expect(screen.getByText("Em andamento")).toBeInTheDocument();
    expect(screen.getByText(/gerente@acme.com/)).toBeInTheDocument();
  });

  it("shows an empty state when there are no projects", async () => {
    mockUser("ENGINEER");
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [] });

    renderPage();
    expect(await screen.findByText("Nenhum projeto encontrado.")).toBeInTheDocument();
  });

  it("hides the 'Novo projeto' button for non-management roles", async () => {
    mockUser("CLIENT");
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [] });

    renderPage();
    await screen.findByText("Nenhum projeto encontrado.");
    expect(screen.queryByRole("button", { name: "Novo projeto" })).not.toBeInTheDocument();
  });

  it("lets management create a project and refreshes the list", async () => {
    mockUser("ADMIN");
    vi.mocked(apiClient.get)
      .mockResolvedValueOnce({ data: [] })
      .mockResolvedValueOnce({
        data: [{ id: 2, name: "Novo Projeto", status: "PLANNING", manager_email: null }],
      });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: "Novo projeto" }));
    await user.type(screen.getByLabelText("Nome"), "Novo Projeto");
    await user.click(screen.getByRole("button", { name: "Criar projeto" }));

    expect(apiClient.post).toHaveBeenCalledWith("/projects/", {
      name: "Novo Projeto",
      description: "",
    });
    expect(await screen.findByText("Novo Projeto")).toBeInTheDocument();
  });

  it("shows an error message when creation fails", async () => {
    mockUser("ADMIN");
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [] });
    vi.mocked(apiClient.post).mockRejectedValueOnce({
      isAxiosError: true,
      response: { data: { detail: "Apenas administradores ou gerentes criam projetos." } },
    });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: "Novo projeto" }));
    await user.type(screen.getByLabelText("Nome"), "Novo Projeto");
    await user.click(screen.getByRole("button", { name: "Criar projeto" }));

    expect(
      await screen.findByText("Apenas administradores ou gerentes criam projetos."),
    ).toBeInTheDocument();
  });
});
