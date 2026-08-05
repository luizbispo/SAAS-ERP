import { beforeEach, describe, expect, it } from "vitest";
import {
  currentApiBaseUrl,
  publicApiBaseUrl,
  subdomainFromHostname,
  tenantApiBaseUrl,
  tenantStorage,
} from "./tenant";

describe("tenant", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("builds the public schema base URL from env", () => {
    expect(publicApiBaseUrl()).toBe("http://localhost:8000/api");
  });

  it("builds a tenant-specific base URL from a subdomain", () => {
    expect(tenantApiBaseUrl("acme")).toBe("http://acme.localhost:8000/api");
  });

  it("falls back to the public base URL when no tenant is stored", () => {
    expect(tenantStorage.get()).toBeNull();
    expect(currentApiBaseUrl()).toBe(publicApiBaseUrl());
  });

  it("uses the stored tenant subdomain once set", () => {
    tenantStorage.set("acme");
    expect(currentApiBaseUrl()).toBe("http://acme.localhost:8000/api");
  });

  it("clears the stored subdomain", () => {
    tenantStorage.set("acme");
    tenantStorage.clear();
    expect(tenantStorage.get()).toBeNull();
    expect(currentApiBaseUrl()).toBe(publicApiBaseUrl());
  });
});

describe("subdomainFromHostname", () => {
  it("extracts the first label as the subdomain", () => {
    expect(subdomainFromHostname("acme.localhost")).toBe("acme");
    expect(subdomainFromHostname("acme.example.com")).toBe("acme");
  });
});
