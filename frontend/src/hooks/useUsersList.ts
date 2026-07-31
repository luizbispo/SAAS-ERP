import { useEffect, useState } from "react";
import { apiClient } from "../api/client";
import { unwrapList } from "../api/list";
import type { User } from "../types";

export function useUsersList(enabled: boolean) {
  const [users, setUsers] = useState<User[]>([]);

  useEffect(() => {
    if (!enabled) return;
    apiClient
      .get<User[] | { results: User[] }>("/admin/users/")
      .then(({ data }) => setUsers(unwrapList(data)))
      .catch(() => setUsers([]));
  }, [enabled]);

  return users;
}
