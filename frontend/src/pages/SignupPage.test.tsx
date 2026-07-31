import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { SignupPage } from "./SignupPage";
import { useAuth } from "../auth/AuthContext";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

function renderSignupPage() {
  return render(
    <MemoryRouter initialEntries={["/signup"]}>
      <Routes>
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/" element={<p>home page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

async function fillForm(
  user: ReturnType<typeof userEvent.setup>,
  overrides: Partial<{ subdomain: string; password: string; confirmPassword: string }> = {},
) {
  await user.type(screen.getByLabelText("Nome do escritório"), "Acme Engenharia");
  await user.type(screen.getByLabelText("Subdomínio"), overrides.subdomain ?? "acme");
  await user.type(screen.getByLabelText("Seu nome completo"), "Admin Acme");
  await user.type(screen.getByLabelText("Seu e-mail"), "admin@acme.com");
  await user.type(screen.getByLabelText("Senha"), overrides.password ?? "SenhaForte123");
  await user.type(
    screen.getByLabelText("Confirmar senha"),
    overrides.confirmPassword ?? overrides.password ?? "SenhaForte123",
  );
}

describe("SignupPage", () => {
  it("submits and navigates home on success", async () => {
    const user = userEvent.setup();
    const signup = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      signup,
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderSignupPage();
    await fillForm(user);
    await user.click(screen.getByRole("button", { name: "Criar escritório" }));

    expect(signup).toHaveBeenCalledWith({
      company_name: "Acme Engenharia",
      subdomain: "acme",
      admin_full_name: "Admin Acme",
      admin_email: "admin@acme.com",
      admin_password: "SenhaForte123",
    });
    expect(await screen.findByText("home page")).toBeInTheDocument();
  });

  // Regression test: the subdomain field used to carry pattern="[a-z0-9-]+"
  // with no auto-lowercasing on input, so typing an uppercase letter (as a
  // company name naturally invites) silently blocked native form submission.
  it("still submits when the subdomain is typed with uppercase letters", async () => {
    const user = userEvent.setup();
    const signup = vi.fn().mockResolvedValue(undefined);
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      signup,
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderSignupPage();
    await fillForm(user, { subdomain: "Acme" });
    await user.click(screen.getByRole("button", { name: "Criar escritório" }));

    expect(signup).toHaveBeenCalledWith(
      expect.objectContaining({ subdomain: "acme" }),
    );
  });

  it("blocks submission client-side when passwords do not match", async () => {
    const user = userEvent.setup();
    const signup = vi.fn();
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      signup,
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderSignupPage();
    await fillForm(user, { password: "SenhaForte123", confirmPassword: "Diferente123" });
    await user.click(screen.getByRole("button", { name: "Criar escritório" }));

    expect(await screen.findByText("As senhas não coincidem.")).toBeInTheDocument();
    expect(signup).not.toHaveBeenCalled();
  });

  it("shows the backend error message when signup fails (e.g. duplicate subdomain)", async () => {
    const user = userEvent.setup();
    const signup = vi.fn().mockRejectedValue({
      isAxiosError: true,
      response: { data: { subdomain: ["Este subdomínio já está em uso."] } },
    });
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      signup,
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderSignupPage();
    await fillForm(user);
    await user.click(screen.getByRole("button", { name: "Criar escritório" }));

    expect(await screen.findByText("Este subdomínio já está em uso.")).toBeInTheDocument();
  });
});
