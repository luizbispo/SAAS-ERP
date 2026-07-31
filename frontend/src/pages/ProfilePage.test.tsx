import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProfilePage } from "./ProfilePage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../api/client", () => ({
  apiClient: { patch: vi.fn(), post: vi.fn() },
}));

const baseUser = {
  id: 1,
  email: "admin@acme.com",
  full_name: "Admin Acme",
  role: "ADMIN" as const,
  is_active: true,
  created_at: "",
  updated_at: "",
};

describe("ProfilePage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.patch).mockReset();
    vi.mocked(apiClient.post).mockReset();
  });

  it("saves profile changes and refreshes the session user", async () => {
    const refreshUser = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useAuth).mockReturnValue({
      user: baseUser,
      loading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser,
    });
    vi.mocked(apiClient.patch).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    render(<ProfilePage />);

    const nameInput = screen.getByLabelText("Nome completo");
    await user.clear(nameInput);
    await user.type(nameInput, "Novo Nome");
    await user.click(screen.getByRole("button", { name: "Salvar" }));

    expect(apiClient.patch).toHaveBeenCalledWith("/users/me/", {
      full_name: "Novo Nome",
      email: "admin@acme.com",
    });
    expect(refreshUser).toHaveBeenCalledOnce();
    expect(await screen.findByText("Dados atualizados.")).toBeInTheDocument();
  });

  it("shows the backend error when saving the profile fails", async () => {
    vi.mocked(useAuth).mockReturnValue({
      user: baseUser,
      loading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });
    vi.mocked(apiClient.patch).mockRejectedValueOnce({
      isAxiosError: true,
      response: { data: { email: ["Já existe uma conta com este e-mail."] } },
    });

    const user = userEvent.setup();
    render(<ProfilePage />);
    await user.click(screen.getByRole("button", { name: "Salvar" }));

    expect(
      await screen.findByText("Já existe uma conta com este e-mail."),
    ).toBeInTheDocument();
  });

  it("changes the password when the confirmation matches", async () => {
    vi.mocked(useAuth).mockReturnValue({
      user: baseUser,
      loading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: undefined });

    const user = userEvent.setup();
    render(<ProfilePage />);

    await user.type(screen.getByLabelText("Senha atual"), "SenhaAntiga123");
    await user.type(screen.getByLabelText("Nova senha"), "SenhaNova456");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "SenhaNova456");
    await user.click(screen.getByRole("button", { name: "Alterar senha" }));

    expect(apiClient.post).toHaveBeenCalledWith("/users/me/password/", {
      old_password: "SenhaAntiga123",
      new_password: "SenhaNova456",
    });
    expect(await screen.findByText("Senha alterada com sucesso.")).toBeInTheDocument();
  });

  it("blocks the password change client-side when confirmation does not match", async () => {
    vi.mocked(useAuth).mockReturnValue({
      user: baseUser,
      loading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    const user = userEvent.setup();
    render(<ProfilePage />);

    await user.type(screen.getByLabelText("Senha atual"), "SenhaAntiga123");
    await user.type(screen.getByLabelText("Nova senha"), "SenhaNova456");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "Diferente789");
    await user.click(screen.getByRole("button", { name: "Alterar senha" }));

    expect(await screen.findByText("As senhas não coincidem.")).toBeInTheDocument();
    expect(apiClient.post).not.toHaveBeenCalled();
  });
});
