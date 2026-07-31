import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider, useAuth } from "./AuthContext";
import { tokenStorage } from "../api/tokens";
import { tenantStorage } from "../api/tenant";

const { apiClient, publicApiClient } = vi.hoisted(() => ({
  apiClient: { get: vi.fn(), post: vi.fn() },
  publicApiClient: { post: vi.fn() },
}));

vi.mock("../api/client", () => ({
  apiClient,
  publicApiClient,
  registerAuthFailureHandler: vi.fn(),
}));

function TestConsumer() {
  const { user, loading, login, signup, logout } = useAuth();

  if (loading) return <p>loading</p>;

  return (
    <div>
      <p>{user ? `logged in as ${user.email}` : "logged out"}</p>
      <button onClick={() => login("acme", "admin@acme.com", "SenhaForte123")}>login</button>
      <button
        onClick={() =>
          signup({
            company_name: "Acme",
            subdomain: "acme",
            admin_full_name: "Admin",
            admin_email: "admin@acme.com",
            admin_password: "SenhaForte123",
          })
        }
      >
        signup
      </button>
      <button onClick={logout}>logout</button>
    </div>
  );
}

describe("AuthContext", () => {
  beforeEach(() => {
    localStorage.clear();
    apiClient.get.mockReset();
    apiClient.post.mockReset();
    publicApiClient.post.mockReset();
  });

  it("starts logged out with no stored session", async () => {
    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );
    expect(await screen.findByText("logged out")).toBeInTheDocument();
    expect(apiClient.get).not.toHaveBeenCalled();
  });

  it("bootstraps the session from storage when a token and tenant are present", async () => {
    tokenStorage.set("access-token", "refresh-token");
    tenantStorage.set("acme");
    apiClient.get.mockResolvedValueOnce({ data: { email: "admin@acme.com" } });

    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );

    expect(await screen.findByText("logged in as admin@acme.com")).toBeInTheDocument();
    expect(apiClient.get).toHaveBeenCalledWith("/users/me/");
  });

  it("clears the token if bootstrapping /users/me/ fails", async () => {
    tokenStorage.set("stale-access", "stale-refresh");
    tenantStorage.set("acme");
    apiClient.get.mockRejectedValueOnce(new Error("401"));

    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );

    expect(await screen.findByText("logged out")).toBeInTheDocument();
    expect(tokenStorage.getAccess()).toBeNull();
  });

  it("logs in: sets the tenant, stores tokens, and fetches the user", async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValueOnce({ data: { access: "a", refresh: "r" } });
    apiClient.get.mockResolvedValueOnce({ data: { email: "admin@acme.com" } });

    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );

    await screen.findByText("logged out");
    await user.click(screen.getByText("login"));

    expect(await screen.findByText("logged in as admin@acme.com")).toBeInTheDocument();
    expect(tenantStorage.get()).toBe("acme");
    expect(tokenStorage.getAccess()).toBe("a");
    expect(apiClient.post).toHaveBeenCalledWith("/auth/login/", {
      email: "admin@acme.com",
      password: "SenhaForte123",
    });
  });

  it("signs up: posts to the public client, then behaves like a logged-in session", async () => {
    const user = userEvent.setup();
    publicApiClient.post.mockResolvedValueOnce({ data: { access: "a", refresh: "r" } });
    apiClient.get.mockResolvedValueOnce({ data: { email: "admin@acme.com" } });

    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );

    await screen.findByText("logged out");
    await user.click(screen.getByText("signup"));

    expect(await screen.findByText("logged in as admin@acme.com")).toBeInTheDocument();
    expect(publicApiClient.post).toHaveBeenCalledWith(
      "/signup/",
      expect.objectContaining({ subdomain: "acme" }),
    );
    expect(tenantStorage.get()).toBe("acme");
  });

  it("logs out: clears tokens and user state", async () => {
    const user = userEvent.setup();
    tokenStorage.set("access-token", "refresh-token");
    tenantStorage.set("acme");
    apiClient.get.mockResolvedValueOnce({ data: { email: "admin@acme.com" } });

    render(
      <AuthProvider>
        <TestConsumer />
      </AuthProvider>,
    );

    await screen.findByText("logged in as admin@acme.com");
    await act(async () => {
      await user.click(screen.getByText("logout"));
    });

    await waitFor(() => expect(screen.getByText("logged out")).toBeInTheDocument());
    expect(tokenStorage.getAccess()).toBeNull();
  });
});
