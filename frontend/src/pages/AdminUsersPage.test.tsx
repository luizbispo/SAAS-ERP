import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AdminUsersPage } from "./AdminUsersPage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";
import type { User } from "../types";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../api/client", () => ({
  apiClient: { get: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}));

const admin: User = {
  id: 1,
  email: "admin@acme.com",
  full_name: "Admin Acme",
  role: "ADMIN",
  is_active: true,
  created_at: "",
  updated_at: "",
};

const engineer: User = {
  id: 2,
  email: "eng@acme.com",
  full_name: "Engenheira",
  role: "ENGINEER",
  is_active: true,
  created_at: "",
  updated_at: "",
};

function mockCurrentUser(user: User) {
  vi.mocked(useAuth).mockReturnValue({
    user,
    loading: false,
    login: vi.fn(),
    signup: vi.fn(),
    logout: vi.fn(),
    refreshUser: vi.fn(),
  });
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/admin/users"]}>
      <Routes>
        <Route path="/admin/users" element={<AdminUsersPage />} />
        <Route path="/" element={<p>home page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("AdminUsersPage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.patch).mockReset();
    vi.mocked(apiClient.delete).mockReset();
  });

  it("redirects non-management users home", async () => {
    mockCurrentUser({ ...engineer });
    renderPage();
    expect(await screen.findByText("home page")).toBeInTheDocument();
    expect(apiClient.get).not.toHaveBeenCalled();
  });

  it("lists tenant users for management", async () => {
    mockCurrentUser(admin);
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [admin, engineer] });

    renderPage();

    expect(await screen.findByText("eng@acme.com")).toBeInTheDocument();
    expect(screen.getByText("admin@acme.com")).toBeInTheDocument();
  });

  it("changes another user's role", async () => {
    mockCurrentUser(admin);
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [admin, engineer] });
    vi.mocked(apiClient.patch).mockResolvedValueOnce({
      data: { ...engineer, role: "MANAGER" },
    });

    renderPage();
    await screen.findByText("eng@acme.com");

    const selects = screen.getAllByRole("combobox");
    // First row is the current user (admin, disabled); second is the engineer.
    const engineerSelect = selects[1];
    await userEvent.selectOptions(engineerSelect, "MANAGER");

    expect(apiClient.patch).toHaveBeenCalledWith("/admin/users/2/", { role: "MANAGER" });
  });

  it("cannot change its own role or deactivate itself", async () => {
    mockCurrentUser(admin);
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [admin, engineer] });

    renderPage();
    await screen.findByText("eng@acme.com");

    const selects = screen.getAllByRole("combobox");
    expect(selects[0]).toBeDisabled();
    const toggleButtons = screen.getAllByRole("button", { name: /Ativo — desativar/ });
    expect(toggleButtons[0]).toBeDisabled();
    expect(screen.queryAllByRole("button", { name: "Excluir" })).toHaveLength(1);
  });

  it("toggles another user's active status", async () => {
    mockCurrentUser(admin);
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [admin, engineer] });
    vi.mocked(apiClient.patch).mockResolvedValueOnce({
      data: { ...engineer, is_active: false },
    });

    renderPage();
    await screen.findByText("eng@acme.com");

    const toggleButtons = screen.getAllByRole("button", { name: /Ativo — desativar/ });
    await userEvent.click(toggleButtons[1]);

    expect(apiClient.patch).toHaveBeenCalledWith("/admin/users/2/", { is_active: false });
    expect(await screen.findByRole("button", { name: "Inativo — ativar" })).toBeInTheDocument();
  });

  it("deletes another user", async () => {
    mockCurrentUser(admin);
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [admin, engineer] });
    vi.mocked(apiClient.delete).mockResolvedValueOnce({ data: undefined });

    renderPage();
    await screen.findByText("eng@acme.com");

    await userEvent.click(screen.getByRole("button", { name: "Excluir" }));

    expect(apiClient.delete).toHaveBeenCalledWith("/admin/users/2/");
    expect(screen.queryByText("eng@acme.com")).not.toBeInTheDocument();
  });
});
