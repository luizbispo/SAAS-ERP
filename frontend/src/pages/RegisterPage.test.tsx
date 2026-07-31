import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { RegisterPage } from "./RegisterPage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../api/client", () => ({
  apiClient: { post: vi.fn() },
}));

function renderRegisterPage() {
  return render(
    <MemoryRouter initialEntries={["/register"]}>
      <Routes>
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/" element={<p>home page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

async function fillForm(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByPlaceholderText("ex: acme"), "acme");
  await user.type(screen.getByLabelText("Nome completo"), "Novo Membro");
  await user.type(screen.getByLabelText("E-mail"), "novo@acme.com");
  await user.type(screen.getByLabelText("Senha"), "SenhaForte123");
  await user.type(screen.getByLabelText("Confirmar senha"), "SenhaForte123");
}

describe("RegisterPage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.post).mockReset();
  });

  it("registers the user then logs them in and navigates home", async () => {
    const login = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login,
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderRegisterPage();
    await fillForm(user);
    await user.click(screen.getByRole("button", { name: "Criar conta" }));

    expect(apiClient.post).toHaveBeenCalledWith("/auth/register/", {
      email: "novo@acme.com",
      password: "SenhaForte123",
      full_name: "Novo Membro",
    });
    expect(login).toHaveBeenCalledWith("acme", "novo@acme.com", "SenhaForte123");
    expect(await screen.findByText("home page")).toBeInTheDocument();
  });

  it("blocks submission client-side when passwords do not match", async () => {
    const login = vi.fn();
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login,
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    const user = userEvent.setup();
    renderRegisterPage();
    await user.type(screen.getByPlaceholderText("ex: acme"), "acme");
    await user.type(screen.getByLabelText("Nome completo"), "Novo Membro");
    await user.type(screen.getByLabelText("E-mail"), "novo@acme.com");
    await user.type(screen.getByLabelText("Senha"), "SenhaForte123");
    await user.type(screen.getByLabelText("Confirmar senha"), "Diferente456");
    await user.click(screen.getByRole("button", { name: "Criar conta" }));

    expect(await screen.findByText("As senhas não coincidem.")).toBeInTheDocument();
    expect(apiClient.post).not.toHaveBeenCalled();
    expect(login).not.toHaveBeenCalled();
  });

  it("shows the backend error when registration fails (e.g. duplicate e-mail)", async () => {
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });
    vi.mocked(apiClient.post).mockRejectedValueOnce({
      isAxiosError: true,
      response: { data: { email: ["Este campo deve ser único."] } },
    });

    const user = userEvent.setup();
    renderRegisterPage();
    await fillForm(user);
    await user.click(screen.getByRole("button", { name: "Criar conta" }));

    expect(await screen.findByText("Este campo deve ser único.")).toBeInTheDocument();
  });
});
