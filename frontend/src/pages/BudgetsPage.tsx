import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { apiClient } from "../api/client";
import { unwrapList } from "../api/list";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isClient, isManagement } from "../auth/roles";
import { useProject } from "../hooks/useProject";
import { ProjectSubNav } from "../layout/ProjectSubNav";
import { badgeToneFor } from "../lib/badge";
import type { Budget } from "../types";

export function BudgetsPage() {
  const { projectId } = useParams();
  const { user } = useAuth();
  const { project } = useProject(projectId);

  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [currency, setCurrency] = useState("BRL");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const load = () => {
    setLoading(true);
    apiClient
      .get<Budget[] | { results: Budget[] }>(`/projects/${projectId}/budgets/`)
      .then(({ data }) => setBudgets(unwrapList(data)))
      .catch(() => setError("Não foi possível carregar os orçamentos."))
      .finally(() => setLoading(false));
  };

  useEffect(load, [projectId]);

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    setSubmitting(true);
    try {
      await apiClient.post(`/projects/${projectId}/budgets/`, { title, currency });
      setTitle("");
      setCurrency("BRL");
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDecision = async (budgetId: number, decision: "approve" | "reject") => {
    try {
      await apiClient.post(`/projects/${projectId}/budgets/${budgetId}/${decision}/`);
      load();
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  const isProjectClient = isClient(user) && project?.client === user?.id;
  const canDecide = isManagement(user) || isProjectClient;

  return (
    <div>
      <h1>Orçamentos</h1>
      {projectId && <ProjectSubNav projectId={Number(projectId)} />}

      {!isClient(user) && (
        <div className="page-header">
          <h2>Orçamentos do projeto</h2>
          <button onClick={() => setShowForm((v) => !v)}>
            {showForm ? "Cancelar" : "Novo orçamento"}
          </button>
        </div>
      )}

      {showForm && (
        <form onSubmit={handleCreate} className="inline-form card">
          <label>
            Título
            <input value={title} onChange={(e) => setTitle(e.target.value)} />
          </label>
          <label>
            Moeda
            <input value={currency} onChange={(e) => setCurrency(e.target.value)} maxLength={3} />
          </label>
          {formError && <p className="form-error">{formError}</p>}
          <button type="submit" disabled={submitting}>
            {submitting ? "Criando..." : "Criar orçamento"}
          </button>
        </form>
      )}

      {loading && <p>Carregando...</p>}
      {error && <p className="form-error">{error}</p>}
      {!loading && !error && budgets.length === 0 && <p>Nenhum orçamento encontrado.</p>}

      <ul className="entity-list">
        {budgets.map((budget) => (
          <li key={budget.id} className="entity-row">
            <div>
              <Link to={`/projects/${projectId}/budgets/${budget.id}`}>
                <strong>{budget.title || `Orçamento #${budget.id}`}</strong>
              </Link>{" "}
              <span className={`badge badge-${badgeToneFor(budget.status)}`}>{budget.status}</span>{" "}
              <span className="muted">
                {budget.total_amount} {budget.currency}
              </span>
            </div>
            {budget.status === "DRAFT" && canDecide && (
              <div>
                <button className="link-button" onClick={() => handleDecision(budget.id, "approve")}>
                  Aprovar
                </button>
                <button className="link-button" onClick={() => handleDecision(budget.id, "reject")}>
                  Rejeitar
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
