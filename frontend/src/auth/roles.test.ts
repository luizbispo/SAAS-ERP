import { describe, expect, it } from "vitest";
import { isClient, isManagement } from "./roles";
import type { User } from "../types";

function userWith(role: User["role"]): User {
  return {
    id: 1,
    email: "user@example.com",
    full_name: "Test User",
    role,
    is_active: true,
    created_at: "",
    updated_at: "",
  };
}

describe("isManagement", () => {
  it("is true for ADMIN and MANAGER", () => {
    expect(isManagement(userWith("ADMIN"))).toBe(true);
    expect(isManagement(userWith("MANAGER"))).toBe(true);
  });

  it("is false for other roles and null", () => {
    expect(isManagement(userWith("ENGINEER"))).toBe(false);
    expect(isManagement(userWith("CLIENT"))).toBe(false);
    expect(isManagement(null)).toBe(false);
  });
});

describe("isClient", () => {
  it("is true only for CLIENT", () => {
    expect(isClient(userWith("CLIENT"))).toBe(true);
    expect(isClient(userWith("ADMIN"))).toBe(false);
    expect(isClient(null)).toBe(false);
  });
});
