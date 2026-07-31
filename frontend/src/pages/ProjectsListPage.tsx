import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { apiClient } from "../api/client";
import { unwrapList } from "../api/list";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isManagement } from "../auth/roles";
import { badgeToneFor } from "../lib/badge";
import type { ProjectListItem } from "../types";

const STATUS_LABELS: Record<string, string> = {
  PLANNING: "Planejamento",
  IN_PROGRESS: "Em andamento",
  ON_HOLD: "Em espera",
  COMPLETED: "Concluído",
};

export function ProjectsListPage() {
  const { user } = useAuth();
  const [projects, setProjects] = useState<ProjectListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadProjects = () => {
    setLoading(true);
    apiClient
      .get<ProjectListItem[] | { results: ProjectListItem[] }>("/projects/")
      .then(({ data }) => setProjects(unwrapList(data)))
      .catch(() => setError("Não foi possível carregar os projetos."))
      .finally(() => setLoading(false));
  };

  useEffect(loadProjects, []);

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    setSubmitting(true);
    try {
      await apiClient.post("/projects/", { name, description });
      setName("");
      setDescription("");
      setShowForm(false);
      loadProjects();
    } catch (err) {
      setFormError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1>Projetos</h1>
        {isManagement(user) && (
          <button onClick={() => setShowForm((v) => !v)}>
            {showForm ? "Cancelar" : "Novo projeto"}
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="inline-form card">
          <label>
            Nome
            <input value={name} onChange={(e) => setName(e.target.value)} required />
          </label>
          <label>
            Descrição
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          {formError && <p className="form-error">{formError}</p>}
          <button type="submit" disabled={submitting}>
            {submitting ? "Criando..." : "Criar projeto"}
          </button>
        </form>
      )}

      {loading && <p>Carregando...</p>}
      {error && <p className="form-error">{error}</p>}
      {!loading && !error && projects.length === 0 && <p>Nenhum projeto encontrado.</p>}

      <ul className="entity-list">
        {projects.map((project) => (
          <li key={project.id}>
            <Link to={`/projects/${project.id}`}>
              <strong>{project.name}</strong>{" "}
              <span className={`badge badge-${badgeToneFor(project.status)}`}>
                {STATUS_LABELS[project.status] ?? project.status}
              </span>
            </Link>
            {project.manager_email && <span className="muted"> gerente: {project.manager_email}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
