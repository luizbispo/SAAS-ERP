import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { apiClient } from "../api/client";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isClient, isManagement } from "../auth/roles";
import { useProject } from "../hooks/useProject";
import { ProjectSubNav } from "../layout/ProjectSubNav";
import { badgeToneFor } from "../lib/badge";
import type { Budget, BudgetItem } from "../types";

export function BudgetDetailPage() {
  const { projectId, budgetId } = useParams();
  const { user } = useAuth();
  const { project } = useProject(projectId);

  const [budget, setBudget] = useState<Budget | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [description, setDescription] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [unitPrice, setUnitPrice] = useState("");
  const [itemError, setItemError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    apiClient
      .get<Budget>(`/projects/${projectId}/budgets/${budgetId}/`)
      .then(({ data }) => setBudget(data))
      .catch(() => setError("Não foi possível carregar o orçamento."))
      .finally(() => setLoading(false));
  }, [projectId, budgetId]);

  useEffect(load, [load]);

  const isProjectClient = isClient(user) && project?.client === user?.id;
  const canDecide = isManagement(user) || isProjectClient;
  const canEditItems = budget?.status === "DRAFT" && !isClient(user);

  const handleDecision = async (decision: "approve" | "reject") => {
    try {
      await apiClient.post(`/projects/${projectId}/budgets/${budgetId}/${decision}/`);
      load();
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  const handleAddItem = async (event: FormEvent) => {
    event.preventDefault();
    setItemError(null);
    setSubmitting(true);
    try {
      await apiClient.post(`/budgets/${budgetId}/items/`, {
        description,
        quantity,
        unit_price: unitPrice,
      });
      setDescription("");
      setQuantity("1");
      setUnitPrice("");
      load();
    } catch (err) {
      setItemError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteItem = async (itemId: number) => {
    try {
      await apiClient.delete(`/budgets/${budgetId}/items/${itemId}/`);
      load();
    } catch (err) {
      setItemError(extractApiError(err));
    }
  };

  if (loading) return <p>Carregando...</p>;
  if (error) return <p className="form-error">{error}</p>;
  if (!budget) return null;

  return (
    <div>
      <h1>{budget.title || `Orçamento #${budget.id}`}</h1>
      {projectId && <ProjectSubNav projectId={Number(projectId)} />}

      <section className="card">
        <div className="page-header">
          <h2>
            <span className={`badge badge-${badgeToneFor(budget.status)}`}>{budget.status}</span>{" "}
            Total: {budget.total_amount}{" "}
            {budget.currency}
          </h2>
          <div>
            {budget.status === "DRAFT" && canDecide && (
              <>
                <button onClick={() => handleDecision("approve")}>Aprovar</button>
                <button onClick={() => handleDecision("reject")}>Rejeitar</button>
              </>
            )}
            <Link to={`/projects/${projectId}/budgets/${budgetId}/invoices`}>
              <button>Ver faturas</button>
            </Link>
          </div>
        </div>

        <table className="data-table">
          <thead>
            <tr>
              <th>Descrição</th>
              <th>Qtd.</th>
              <th>Preço unit.</th>
              <th>Subtotal</th>
              {canEditItems && <th />}
            </tr>
          </thead>
          <tbody>
            {budget.items.map((item: BudgetItem) => (
              <tr key={item.id}>
                <td>{item.description}</td>
                <td>{item.quantity}</td>
                <td>{item.unit_price}</td>
                <td>{item.subtotal}</td>
                {canEditItems && (
                  <td>
                    <button className="link-button" onClick={() => handleDeleteItem(item.id)}>
                      Excluir
                    </button>
                  </td>
                )}
              </tr>
            ))}
            {budget.items.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  Nenhum item ainda.
                </td>
              </tr>
            )}
          </tbody>
        </table>

        {canEditItems && (
          <form onSubmit={handleAddItem} className="inline-form-row">
            <input
              placeholder="Descrição"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              required
            />
            <input
              type="number"
              step="0.01"
              placeholder="Quantidade"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
              required
            />
            <input
              type="number"
              step="0.01"
              placeholder="Preço unitário"
              value={unitPrice}
              onChange={(e) => setUnitPrice(e.target.value)}
              required
            />
            <button type="submit" disabled={submitting}>
              {submitting ? "Adicionando..." : "Adicionar item"}
            </button>
          </form>
        )}
        {itemError && <p className="form-error">{itemError}</p>}
      </section>
    </div>
  );
}
