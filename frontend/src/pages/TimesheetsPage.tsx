import { useEffect, useState, type FormEvent } from "react";
import { Navigate, useParams } from "react-router-dom";
import { apiClient } from "../api/client";
import { unwrapList } from "../api/list";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isClient, isManagement } from "../auth/roles";
import { useUsersList } from "../hooks/useUsersList";
import { ProjectSubNav } from "../layout/ProjectSubNav";
import type { TimeEntry, TimesheetSummaryRow } from "../types";

export function TimesheetsPage() {
  const { projectId } = useParams();
  const { user } = useAuth();
  const management = isManagement(user);
  const users = useUsersList(management);

  const [entries, setEntries] = useState<TimeEntry[]>([]);
  const [summary, setSummary] = useState<TimesheetSummaryRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [date, setDate] = useState("");
  const [hours, setHours] = useState("");
  const [description, setDescription] = useState("");
  const [entryUserId, setEntryUserId] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const load = () => {
    setLoading(true);
    Promise.all([
      apiClient.get<TimeEntry[] | { results: TimeEntry[] }>(
        `/projects/${projectId}/timesheets/`,
      ),
      apiClient.get<TimesheetSummaryRow[]>(`/projects/${projectId}/timesheets/summary/`),
    ])
      .then(([entriesRes, summaryRes]) => {
        setEntries(unwrapList(entriesRes.data));
        setSummary(summaryRes.data);
      })
      .catch(() => setError("Não foi possível carregar os apontamentos."))
      .finally(() => setLoading(false));
  };

  const blockedForClient = isClient(user);

  useEffect(() => {
    if (!blockedForClient) load();
  }, [projectId, blockedForClient]);

  if (blockedForClient) {
    return <Navigate to={`/projects/${projectId}`} replace />;
  }

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    setSubmitting(true);
    try {
      await apiClient.post(`/projects/${projectId}/timesheets/`, {
        date,
        hours,
        description,
        ...(management && entryUserId ? { user: Number(entryUserId) } : {}),
      });
      setDate("");
      setHours("");
      setDescription("");
      setEntryUserId("");
      load();
    } catch (err) {
      setFormError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (entryId: number) => {
    try {
      await apiClient.delete(`/projects/${projectId}/timesheets/${entryId}/`);
      load();
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  return (
    <div>
      <h1>Apontamento de horas</h1>
      {projectId && <ProjectSubNav projectId={Number(projectId)} />}

      <section className="card">
        <h2>Novo apontamento</h2>
        <form onSubmit={handleCreate} className="inline-form-row">
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
          <input
            type="number"
            step="0.01"
            min="0.01"
            max="24"
            placeholder="Horas"
            value={hours}
            onChange={(e) => setHours(e.target.value)}
            required
          />
          <input
            placeholder="Descrição (opcional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          {management && (
            <select value={entryUserId} onChange={(e) => setEntryUserId(e.target.value)}>
              <option value="">Para mim</option>
              {users
                .filter((u) => u.role !== "CLIENT")
                .map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name || u.email}
                  </option>
                ))}
            </select>
          )}
          <button type="submit" disabled={submitting}>
            {submitting ? "Salvando..." : "Lançar horas"}
          </button>
        </form>
        {formError && <p className="form-error">{formError}</p>}
      </section>

      {loading && <p>Carregando...</p>}
      {error && <p className="form-error">{error}</p>}

      <section className="card">
        <h2>Resumo por pessoa</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Pessoa</th>
              <th>Total de horas</th>
            </tr>
          </thead>
          <tbody>
            {summary.map((row) => (
              <tr key={row.user_id}>
                <td>{row.user__email}</td>
                <td>{row.total_hours}</td>
              </tr>
            ))}
            {summary.length === 0 && (
              <tr>
                <td colSpan={2} className="muted">
                  Nenhum apontamento ainda.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>Apontamentos</h2>
        <ul className="entity-list">
          {entries.map((entry) => (
            <li key={entry.id} className="entity-row">
              <div>
                <strong>{entry.date}</strong> — {entry.hours}h
                {entry.description && <span className="muted"> · {entry.description}</span>}
                {management && <span className="muted"> · {entry.user_email}</span>}
              </div>
              <button className="link-button" onClick={() => handleDelete(entry.id)}>
                Excluir
              </button>
            </li>
          ))}
          {entries.length === 0 && <li className="muted">Nenhum apontamento ainda.</li>}
        </ul>
      </section>
    </div>
  );
}
