import { useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { apiClient } from "../api/client";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isManagement } from "../auth/roles";
import { useProject } from "../hooks/useProject";
import { useUsersList } from "../hooks/useUsersList";
import { ProjectSubNav } from "../layout/ProjectSubNav";
import { badgeToneFor } from "../lib/badge";
import type { ProjectStatus } from "../types";

const STATUS_OPTIONS: { value: ProjectStatus; label: string }[] = [
  { value: "PLANNING", label: "Planejamento" },
  { value: "IN_PROGRESS", label: "Em andamento" },
  { value: "ON_HOLD", label: "Em espera" },
  { value: "COMPLETED", label: "Concluído" },
];

export function ProjectDetailPage() {
  const { projectId } = useParams();
  const { user } = useAuth();
  const { project, loading, error, reload } = useProject(projectId);
  const management = isManagement(user);
  const users = useUsersList(management);

  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  const [memberUserId, setMemberUserId] = useState("");
  const [memberError, setMemberError] = useState<string | null>(null);

  if (loading) return <p>Carregando...</p>;
  if (error) return <p className="form-error">{error}</p>;
  if (!project) return null;

  const handleSave = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaveError(null);
    setSaving(true);
    try {
      await apiClient.patch(`/projects/${project.id}/`, {
        name: form.get("name"),
        description: form.get("description"),
        status: form.get("status"),
        start_date: form.get("start_date") || null,
        end_date: form.get("end_date") || null,
        manager: form.get("manager") || null,
        client: form.get("client") || null,
      });
      reload();
    } catch (err) {
      setSaveError(extractApiError(err));
    } finally {
      setSaving(false);
    }
  };

  const handleAddMember = async (event: FormEvent) => {
    event.preventDefault();
    setMemberError(null);
    try {
      await apiClient.post(`/projects/${project.id}/members/`, { user: Number(memberUserId) });
      setMemberUserId("");
      reload();
    } catch (err) {
      setMemberError(extractApiError(err));
    }
  };

  const handleRemoveMember = async (memberId: number) => {
    try {
      await apiClient.delete(`/projects/${project.id}/members/${memberId}/`);
      reload();
    } catch (err) {
      setMemberError(extractApiError(err));
    }
  };

  const internalUsers = users.filter((u) => u.role !== "CLIENT");
  const clientUsers = users.filter((u) => u.role === "CLIENT");
  const memberCandidates = internalUsers.filter(
    (u) => !project.members.some((m) => m.user === u.id),
  );

  return (
    <div>
      <h1>{project.name}</h1>
      <ProjectSubNav projectId={project.id} />

      <section className="card">
        <h2>Detalhes</h2>
        {management ? (
          <form onSubmit={handleSave} className="inline-form">
            <label>
              Nome
              <input name="name" defaultValue={project.name} required />
            </label>
            <label>
              Descrição
              <textarea name="description" defaultValue={project.description} />
            </label>
            <label>
              Status
              <select name="status" defaultValue={project.status}>
                {STATUS_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Início
              <input type="date" name="start_date" defaultValue={project.start_date ?? ""} />
            </label>
            <label>
              Fim
              <input type="date" name="end_date" defaultValue={project.end_date ?? ""} />
            </label>
            <label>
              Gerente responsável
              <select name="manager" defaultValue={project.manager ?? ""}>
                <option value="">Sem gerente</option>
                {internalUsers.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name || u.email}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Cliente vinculado
              <select name="client" defaultValue={project.client ?? ""}>
                <option value="">Sem cliente</option>
                {clientUsers.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name || u.email}
                  </option>
                ))}
              </select>
            </label>
            {saveError && <p className="form-error">{saveError}</p>}
            <button type="submit" disabled={saving}>
              {saving ? "Salvando..." : "Salvar"}
            </button>
          </form>
        ) : (
          <dl className="detail-grid">
            <dt>Descrição</dt>
            <dd>{project.description || "—"}</dd>
            <dt>Status</dt>
            <dd>
              <span className={`badge badge-${badgeToneFor(project.status)}`}>
                {project.status}
              </span>
            </dd>
            <dt>Gerente</dt>
            <dd>{project.manager_email ?? "—"}</dd>
            <dt>Cliente</dt>
            <dd>{project.client_email ?? "—"}</dd>
          </dl>
        )}
      </section>

      <section className="card">
        <h2>Equipe</h2>
        <ul className="entity-list">
          {project.members.map((member) => (
            <li key={member.id}>
              {member.user_email} <span className="muted">({member.user_role})</span>
              {management && (
                <button className="link-button" onClick={() => handleRemoveMember(member.id)}>
                  Remover
                </button>
              )}
            </li>
          ))}
          {project.members.length === 0 && <li className="muted">Nenhum membro alocado.</li>}
        </ul>

        {management && (
          <form onSubmit={handleAddMember} className="inline-form-row">
            <select
              value={memberUserId}
              onChange={(e) => setMemberUserId(e.target.value)}
              required
            >
              <option value="">Selecione um usuário...</option>
              {memberCandidates.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.full_name || u.email} ({u.role})
                </option>
              ))}
            </select>
            <button type="submit" disabled={!memberUserId}>
              Adicionar
            </button>
          </form>
        )}
        {memberError && <p className="form-error">{memberError}</p>}
      </section>
    </div>
  );
}
