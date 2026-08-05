import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ResetPasswordPage } from "./ResetPasswordPage";
import { apiClient } from "../api/client";
import { tenantStorage } from "../api/tenant";

vi.mock("../api/client", () => ({
  apiClient: { post: vi.fn() },
}));

function renderPage(search: string) {
  return render(
    <MemoryRouter initialEntries={[`/reset-password${search}`]}>
      <Routes>
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/login" element={<p>login page</p>} />
        <Route path="/forgot-password" element={<p>forgot password page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("ResetPasswordPage", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.mocked(apiClient.post).mockReset();
  });

  it("shows an invalid-link message when uid/token are missing", () => {
    renderPage("");
    expect(screen.getByText("Link inválido")).toBeInTheDocument();
    expect(screen.getByText("Solicitar um novo link")).toBeInTheDocument();
    expect(apiClient.post).not.toHaveBeenCalled();
  });

  it("sets the password and shows a success message", async () => {
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: undefined });
    const user = userEvent.setup();
    renderPage("?uid=abc123&token=xyz789");

    await user.type(screen.getByLabelText("Nova senha"), "SenhaNova123!");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "SenhaNova123!");
    await user.click(screen.getByRole("button", { name: "Definir senha" }));

    expect(apiClient.post).toHaveBeenCalledWith("/auth/password-reset/confirm/", {
      uid: "abc123",
      token: "xyz789",
      new_password: "SenhaNova123!",
    });
    expect(await screen.findByText("Senha definida")).toBeInTheDocument();
  });

  it("blocks submission client-side when passwords do not match", async () => {
    const user = userEvent.setup();
    renderPage("?uid=abc123&token=xyz789");

    await user.type(screen.getByLabelText("Nova senha"), "SenhaNova123!");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "Diferente456!");
    await user.click(screen.getByRole("button", { name: "Definir senha" }));

    expect(await screen.findByText("As senhas não coincidem.")).toBeInTheDocument();
    expect(apiClient.post).not.toHaveBeenCalled();
  });

  it("shows the backend error for an invalid/expired token", async () => {
    vi.mocked(apiClient.post).mockRejectedValueOnce({
      isAxiosError: true,
      response: { data: { detail: "Link inválido ou expirado." } },
    });
    const user = userEvent.setup();
    renderPage("?uid=abc123&token=expired");

    await user.type(screen.getByLabelText("Nova senha"), "SenhaNova123!");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "SenhaNova123!");
    await user.click(screen.getByRole("button", { name: "Definir senha" }));

    expect(await screen.findByText("Link inválido ou expirado.")).toBeInTheDocument();
  });

  it("derives the tenant subdomain from the current hostname on mount", () => {
    renderPage("?uid=abc123&token=xyz789");
    // jsdom's default test origin is http://localhost/, so the "subdomain"
    // resolves to "localhost" — just confirms the effect ran and stored one.
    expect(tenantStorage.get()).toBe("localhost");
  });
});
