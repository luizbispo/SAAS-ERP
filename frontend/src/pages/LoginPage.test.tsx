import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { LoginPage } from "./LoginPage";
import { useAuth } from "../auth/AuthContext";
import { tenantStorage } from "../api/tenant";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

function renderLoginPage() {
  return render(
    <MemoryRouter initialEntries={["/login"]}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<p>home page</p>} />
        <Route path="/signup" element={<p>signup page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("LoginPage", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("prefills the subdomain field from storage", () => {
    tenantStorage.set("acme");
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderLoginPage();
    expect(screen.getByPlaceholderText("ex: acme")).toHaveValue("acme");
  });

  it("submits the form and navigates home on success", async () => {
    const user = userEvent.setup();
    const login = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login,
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderLoginPage();
    await user.type(screen.getByPlaceholderText("ex: acme"), "Acme");
    await user.type(screen.getByLabelText("E-mail"), "admin@acme.com");
    await user.type(screen.getByLabelText("Senha"), "SenhaForte123");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(login).toHaveBeenCalledWith("acme", "admin@acme.com", "SenhaForte123");
    expect(await screen.findByText("home page")).toBeInTheDocument();
  });

  it("shows an error message when login fails and does not navigate", async () => {
    const user = userEvent.setup();
    const login = vi.fn().mockRejectedValue(new Error("invalid credentials"));
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login,
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderLoginPage();
    await user.type(screen.getByPlaceholderText("ex: acme"), "acme");
    await user.type(screen.getByLabelText("E-mail"), "admin@acme.com");
    await user.type(screen.getByLabelText("Senha"), "wrong-password");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("Erro inesperado. Tente novamente.")).toBeInTheDocument();
    expect(screen.queryByText("home page")).not.toBeInTheDocument();
  });
});
