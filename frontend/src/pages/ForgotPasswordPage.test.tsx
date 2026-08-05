import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ForgotPasswordPage } from "./ForgotPasswordPage";
import { apiClient } from "../api/client";
import { tenantStorage } from "../api/tenant";

vi.mock("../api/client", () => ({
  apiClient: { post: vi.fn() },
}));

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/forgot-password"]}>
      <Routes>
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/login" element={<p>login page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("ForgotPasswordPage", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.mocked(apiClient.post).mockReset();
  });

  it("submits the subdomain + email and shows a generic confirmation", async () => {
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByPlaceholderText("ex: acme"), "acme");
    await user.type(screen.getByLabelText("E-mail"), "user@acme.com");
    await user.click(screen.getByRole("button", { name: "Enviar link de redefinição" }));

    expect(apiClient.post).toHaveBeenCalledWith("/auth/password-reset/", {
      email: "user@acme.com",
    });
    expect(tenantStorage.get()).toBe("acme");
    expect(await screen.findByText("Verifique seu e-mail")).toBeInTheDocument();
  });

  it("shows the same confirmation even when the request fails silently server-side", async () => {
    // Backend always returns 200 regardless of whether the e-mail exists —
    // this just verifies the client doesn't add its own enumeration tell.
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByPlaceholderText("ex: acme"), "acme");
    await user.type(screen.getByLabelText("E-mail"), "nao-existe@acme.com");
    await user.click(screen.getByRole("button", { name: "Enviar link de redefinição" }));

    expect(await screen.findByText("Verifique seu e-mail")).toBeInTheDocument();
  });

  it("shows an error message when the request itself fails (e.g. network)", async () => {
    vi.mocked(apiClient.post).mockRejectedValueOnce(new Error("network down"));
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByPlaceholderText("ex: acme"), "acme");
    await user.type(screen.getByLabelText("E-mail"), "user@acme.com");
    await user.click(screen.getByRole("button", { name: "Enviar link de redefinição" }));

    expect(await screen.findByText("Erro inesperado. Tente novamente.")).toBeInTheDocument();
  });
});
