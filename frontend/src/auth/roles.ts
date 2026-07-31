import type { User } from "../types";

export function isManagement(user: User | null): boolean {
  return user?.role === "ADMIN" || user?.role === "MANAGER";
}

export function isClient(user: User | null): boolean {
  return user?.role === "CLIENT";
}
