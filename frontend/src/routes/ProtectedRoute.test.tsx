import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { ProtectedRoute } from "./ProtectedRoute";
import { useAuth } from "../auth/AuthContext";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/login" element={<p>login page</p>} />
        <Route element={<ProtectedRoute />}>
          <Route path="/" element={<p>protected content</p>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

describe("ProtectedRoute", () => {
  it("shows a loading state while auth is resolving", () => {
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: true,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderAt("/");
    expect(screen.getByText("Carregando...")).toBeInTheDocument();
  });

  it("redirects to /login when there is no user", () => {
    vi.mocked(useAuth).mockReturnValue({
      user: null,
      loading: false,
      login: vi.fn(),
      signup: vi.fn(),
      logout: vi.fn(),
      refreshUser: vi.fn(),
    });

    renderAt("/");
    expect(screen.getByText("login page")).toBeInTheDocument();
  });

  it("renders the nested route when a user is present", () => {
    vi.mocked(useAuth).mockReturnValue({
      user: {
        id: 1,
        email: "admin@acme.com",
        full_name: "Admin",
        role: "ADMIN",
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

    renderAt("/");
    expect(screen.getByText("protected content")).toBeInTheDocument();
  });
});
