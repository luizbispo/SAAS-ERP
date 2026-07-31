import axios from "axios";
import MockAdapter from "axios-mock-adapter";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient, registerAuthFailureHandler } from "./client";
import { tokenStorage } from "./tokens";
import { tenantStorage } from "./tenant";

// apiClient resolves its own adapter at request time from its own instance
// defaults, and refreshAccessToken() calls the *global* axios.post — so both
// need their own mock adapter.
const apiMock = new MockAdapter(apiClient);
const globalMock = new MockAdapter(axios);

describe("apiClient auth interceptor", () => {
  beforeEach(() => {
    apiMock.reset();
    globalMock.reset();
    localStorage.clear();
    tenantStorage.set("acme");
    tokenStorage.set("expired-access", "valid-refresh");
  });

  it("attaches the Authorization header and resolves tenant baseURL per request", async () => {
    apiMock.onGet("/users/me/").reply((config) => {
      expect(config.headers?.Authorization).toBe("Bearer expired-access");
      expect(config.baseURL).toBe("http://acme.localhost:8000/api");
      return [200, { email: "admin@acme.com" }];
    });

    const { data } = await apiClient.get("/users/me/");
    expect(data.email).toBe("admin@acme.com");
  });

  it("refreshes the token on 401 and retries the original request once", async () => {
    let callCount = 0;
    apiMock.onGet("/projects/").reply(() => {
      callCount += 1;
      if (callCount === 1) return [401, { detail: "token expirado" }];
      return [200, [{ id: 1, name: "Reforma Alfa" }]];
    });
    globalMock.onPost(/\/auth\/refresh\/$/).reply(200, { access: "new-access" });

    const { data } = await apiClient.get("/projects/");

    expect(data).toEqual([{ id: 1, name: "Reforma Alfa" }]);
    expect(callCount).toBe(2);
    expect(tokenStorage.getAccess()).toBe("new-access");
  });

  it("clears tokens and notifies auth-failure when the refresh call itself fails", async () => {
    const onAuthFailure = vi.fn();
    registerAuthFailureHandler(onAuthFailure);

    apiMock.onGet("/projects/").reply(401);
    globalMock.onPost(/\/auth\/refresh\/$/).reply(401);

    await expect(apiClient.get("/projects/")).rejects.toBeTruthy();

    expect(tokenStorage.getAccess()).toBeNull();
    expect(tokenStorage.getRefresh()).toBeNull();
    expect(onAuthFailure).toHaveBeenCalledOnce();
  });

  it("does not attempt a refresh loop when the login endpoint itself returns 401", async () => {
    apiMock.onPost("/auth/login/").reply(401, { detail: "credenciais inválidas" });

    await expect(
      apiClient.post("/auth/login/", { email: "x", password: "y" }),
    ).rejects.toMatchObject({ response: { status: 401 } });

    expect(globalMock.history.post.length).toBe(0);
  });

  it("shares a single in-flight refresh across concurrent 401s", async () => {
    // Both requests 401 once, then succeed once retried with the fresh token.
    apiMock.onGet("/projects/").replyOnce(401);
    apiMock.onGet("/projects/").reply(200, []);
    apiMock.onGet("/budgets/").replyOnce(401);
    apiMock.onGet("/budgets/").reply(200, []);

    let refreshCalls = 0;
    globalMock.onPost(/\/auth\/refresh\/$/).reply(() => {
      refreshCalls += 1;
      return [200, { access: "new-access" }];
    });

    await Promise.all([apiClient.get("/projects/"), apiClient.get("/budgets/")]);

    expect(refreshCalls).toBe(1);
  });
});
