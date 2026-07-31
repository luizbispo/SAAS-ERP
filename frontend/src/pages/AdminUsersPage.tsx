import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { apiClient } from "../api/client";
import { unwrapList } from "../api/list";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isManagement } from "../auth/roles";
import type { Role, User } from "../types";

const ROLE_OPTIONS: Role[] = ["ADMIN", "MANAGER", "ENGINEER", "ARCHITECT", "CLIENT"];

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [savingId, setSavingId] = useState<number | null>(null);

  const load = () => {
    setLoading(true);
    apiClient
      .get<User[] | { results: User[] }>("/admin/users/")
      .then(({ data }) => setUsers(unwrapList(data)))
      .catch(() => setError("Não foi possível carregar os usuários."))
      .finally(() => setLoading(false));
  };

  const management = isManagement(currentUser);

  useEffect(() => {
    if (management) load();
  }, [management]);

  if (!management) {
    return <Navigate to="/" replace />;
  }

  const handleRoleChange = async (targetUser: User, role: Role) => {
    setError(null);
    setSavingId(targetUser.id);
    try {
      const { data } = await apiClient.patch<User>(`/admin/users/${targetUser.id}/`, { role });
      setUsers((prev) => prev.map((u) => (u.id === data.id ? data : u)));
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSavingId(null);
    }
  };

  const handleToggleActive = async (targetUser: User) => {
    setError(null);
    setSavingId(targetUser.id);
    try {
      const { data } = await apiClient.patch<User>(`/admin/users/${targetUser.id}/`, {
        is_active: !targetUser.is_active,
      });
      setUsers((prev) => prev.map((u) => (u.id === data.id ? data : u)));
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSavingId(null);
    }
  };

  const handleDelete = async (targetUser: User) => {
    setError(null);
    try {
      await apiClient.delete(`/admin/users/${targetUser.id}/`);
      setUsers((prev) => prev.filter((u) => u.id !== targetUser.id));
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  return (
    <div>
      <h1>Usuários</h1>
      <p className="muted">
        Novos usuários se cadastram em <code>/register</code> com o subdomínio deste
        escritório — esta tela só gerencia papel e status de contas existentes.
      </p>

      {loading && <p>Carregando...</p>}
      {error && <p className="form-error">{error}</p>}

      {!loading && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Nome</th>
              <th>E-mail</th>
              <th>Papel</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.full_name || "—"}</td>
                <td>{u.email}</td>
                <td>
                  <select
                    value={u.role}
                    disabled={savingId === u.id || u.id === currentUser?.id}
                    onChange={(e) => handleRoleChange(u, e.target.value as Role)}
                  >
                    {ROLE_OPTIONS.map((role) => (
                      <option key={role} value={role}>
                        {role}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  <button
                    className="link-button"
                    disabled={savingId === u.id || u.id === currentUser?.id}
                    onClick={() => handleToggleActive(u)}
                  >
                    {u.is_active ? "Ativo — desativar" : "Inativo — ativar"}
                  </button>
                </td>
                <td>
                  {u.id !== currentUser?.id && (
                    <button className="link-button" onClick={() => handleDelete(u)}>
                      Excluir
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {users.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  Nenhum usuário encontrado.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      )}
    </div>
  );
}
