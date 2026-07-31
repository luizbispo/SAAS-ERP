import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { apiClient } from "../api/client";
import { unwrapList } from "../api/list";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isManagement } from "../auth/roles";
import { ProjectSubNav } from "../layout/ProjectSubNav";
import { badgeToneFor } from "../lib/badge";
import type { Budget, Invoice } from "../types";

export function InvoicesPage() {
  const { projectId, budgetId } = useParams();
  const { user } = useAuth();
  const management = isManagement(user);

  const [budget, setBudget] = useState<Budget | null>(null);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [issueDate, setIssueDate] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [amount, setAmount] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([
      apiClient.get<Budget>(`/projects/${projectId}/budgets/${budgetId}/`),
      apiClient.get<Invoice[] | { results: Invoice[] }>(`/budgets/${budgetId}/invoices/`),
    ])
      .then(([budgetRes, invoicesRes]) => {
        setBudget(budgetRes.data);
        setInvoices(unwrapList(invoicesRes.data));
      })
      .catch(() => setError("Não foi possível carregar as faturas."))
      .finally(() => setLoading(false));
  }, [projectId, budgetId]);

  useEffect(load, [load]);

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    setSubmitting(true);
    try {
      await apiClient.post(`/budgets/${budgetId}/invoices/`, {
        issue_date: issueDate,
        due_date: dueDate,
        amount: amount || undefined,
      });
      setIssueDate("");
      setDueDate("");
      setAmount("");
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleAction = async (invoiceId: number, action: "mark-paid" | "cancel") => {
    try {
      await apiClient.post(`/budgets/${budgetId}/invoices/${invoiceId}/${action}/`);
      load();
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  if (loading) return <p>Carregando...</p>;

  const canCreateInvoice = management && budget?.status === "APPROVED";

  return (
    <div>
      <h1>Faturas</h1>
      {projectId && <ProjectSubNav projectId={Number(projectId)} />}

      <div className="page-header">
        <h2>Faturas do orçamento {budget?.title || `#${budget?.id}`}</h2>
        {canCreateInvoice && (
          <button onClick={() => setShowForm((v) => !v)}>
            {showForm ? "Cancelar" : "Nova fatura"}
          </button>
        )}
      </div>

      {management && budget?.status !== "APPROVED" && (
        <p className="muted">
          Só é possível emitir fatura para um orçamento aprovado (status atual: {budget?.status}).
        </p>
      )}

      {showForm && (
        <form onSubmit={handleCreate} className="inline-form card">
          <label>
            Data de emissão
            <input
              type="date"
              value={issueDate}
              onChange={(e) => setIssueDate(e.target.value)}
              required
            />
          </label>
          <label>
            Data de vencimento
            <input
              type="date"
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
              required
            />
          </label>
          <label>
            Valor (opcional, padrão = total do orçamento)
            <input
              type="number"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
            />
          </label>
          {formError && <p className="form-error">{formError}</p>}
          <button type="submit" disabled={submitting}>
            {submitting ? "Emitindo..." : "Emitir fatura"}
          </button>
        </form>
      )}

      {error && <p className="form-error">{error}</p>}
      {invoices.length === 0 && <p>Nenhuma fatura encontrada.</p>}

      <ul className="entity-list">
        {invoices.map((invoice) => (
          <li key={invoice.id} className="entity-row">
            <div>
              <strong>
                {invoice.amount} {invoice.currency}
              </strong>{" "}
              <span className={`badge badge-${badgeToneFor(invoice.status)}`}>{invoice.status}</span>{" "}
              <span className="muted">
                emissão: {invoice.issue_date} · vencimento: {invoice.due_date}
              </span>
              {invoice.stripe_hosted_invoice_url && (
                <>
                  {" "}
                  ·{" "}
                  <a href={invoice.stripe_hosted_invoice_url} target="_blank" rel="noreferrer">
                    Ver no Stripe
                  </a>
                </>
              )}
            </div>
            {management && invoice.status !== "PAID" && invoice.status !== "CANCELED" && (
              <div>
                <button className="link-button" onClick={() => handleAction(invoice.id, "mark-paid")}>
                  Marcar como paga
                </button>
                <button className="link-button" onClick={() => handleAction(invoice.id, "cancel")}>
                  Cancelar
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
