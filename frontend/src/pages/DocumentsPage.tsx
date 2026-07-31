import { useEffect, useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { apiClient } from "../api/client";
import { unwrapList } from "../api/list";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { isManagement } from "../auth/roles";
import { ProjectSubNav } from "../layout/ProjectSubNav";
import type { DocumentCategory, DocumentVersion, ProjectDocument } from "../types";

const CATEGORY_OPTIONS: { value: DocumentCategory; label: string }[] = [
  { value: "DRAWING", label: "Prancha/Desenho técnico" },
  { value: "SPECIFICATION", label: "Memorial/Especificação" },
  { value: "CONTRACT", label: "Contrato" },
  { value: "REPORT", label: "Relatório" },
  { value: "OTHER", label: "Outro" },
];

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function DocumentsPage() {
  const { projectId } = useParams();
  const { user } = useAuth();
  const management = isManagement(user);

  const [documents, setDocuments] = useState<ProjectDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState<DocumentCategory>("OTHER");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [expandedId, setExpandedId] = useState<number | null>(null);

  const load = () => {
    setLoading(true);
    apiClient
      .get<ProjectDocument[] | { results: ProjectDocument[] }>(
        `/projects/${projectId}/documents/`,
      )
      .then(({ data }) => setDocuments(unwrapList(data)))
      .catch(() => setError("Não foi possível carregar os documentos."))
      .finally(() => setLoading(false));
  };

  useEffect(load, [projectId]);

  const handleCreate = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    setSubmitting(true);
    try {
      await apiClient.post(`/projects/${projectId}/documents/`, { title, category });
      setTitle("");
      setCategory("OTHER");
      setShowForm(false);
      load();
    } catch (err) {
      setFormError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (documentId: number) => {
    try {
      await apiClient.delete(`/projects/${projectId}/documents/${documentId}/`);
      load();
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  return (
    <div>
      <h1>Documentos</h1>
      {projectId && <ProjectSubNav projectId={Number(projectId)} />}

      <div className="page-header">
        <h2>Documentos do projeto</h2>
        <button onClick={() => setShowForm((v) => !v)}>
          {showForm ? "Cancelar" : "Novo documento"}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="inline-form card">
          <label>
            Título
            <input value={title} onChange={(e) => setTitle(e.target.value)} required />
          </label>
          <label>
            Categoria
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as DocumentCategory)}
            >
              {CATEGORY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
          {formError && <p className="form-error">{formError}</p>}
          <button type="submit" disabled={submitting}>
            {submitting ? "Criando..." : "Criar documento"}
          </button>
        </form>
      )}

      {loading && <p>Carregando...</p>}
      {error && <p className="form-error">{error}</p>}
      {!loading && !error && documents.length === 0 && <p>Nenhum documento encontrado.</p>}

      <ul className="entity-list">
        {documents.map((doc) => (
          <li key={doc.id} className="entity-list-item-block">
            <div className="entity-row">
              <div>
                <strong>{doc.title}</strong>{" "}
                <span className="badge">{doc.category}</span>{" "}
                <span className="muted">{doc.versions_count} versão(ões)</span>
              </div>
              <div>
                <button className="link-button" onClick={() => setExpandedId(
                  expandedId === doc.id ? null : doc.id,
                )}>
                  {expandedId === doc.id ? "Fechar" : "Ver versões"}
                </button>
                {management && (
                  <button className="link-button" onClick={() => handleDelete(doc.id)}>
                    Excluir
                  </button>
                )}
              </div>
            </div>
            {doc.latest_version && (
              <p className="muted">
                Última versão: v{doc.latest_version.version} —{" "}
                {doc.latest_version.file_url ? (
                  <a href={doc.latest_version.file_url} target="_blank" rel="noreferrer">
                    {doc.latest_version.file_name}
                  </a>
                ) : (
                  doc.latest_version.file_name
                )}{" "}
                ({formatSize(doc.latest_version.size)})
              </p>
            )}
            {expandedId === doc.id && (
              <DocumentVersions documentId={doc.id} onUploaded={load} />
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function DocumentVersions({
  documentId,
  onUploaded,
}: {
  documentId: number;
  onUploaded: () => void;
}) {
  const [versions, setVersions] = useState<DocumentVersion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [notes, setNotes] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    apiClient
      .get<DocumentVersion[] | { results: DocumentVersion[] }>(
        `/documents/${documentId}/versions/`,
      )
      .then(({ data }) => setVersions(unwrapList(data)))
      .catch(() => setError("Não foi possível carregar as versões."))
      .finally(() => setLoading(false));
  };

  useEffect(load, [documentId]);

  const handleUpload = async (event: FormEvent) => {
    event.preventDefault();
    if (!file) return;
    setUploadError(null);
    setUploading(true);
    const form = new FormData();
    form.append("file", file);
    form.append("notes", notes);
    try {
      await apiClient.post(`/documents/${documentId}/versions/`, form);
      setFile(null);
      setNotes("");
      load();
      onUploaded();
    } catch (err) {
      setUploadError(extractApiError(err));
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="nested-block">
      {loading && <p>Carregando versões...</p>}
      {error && <p className="form-error">{error}</p>}
      <ul className="entity-list">
        {versions.map((version) => (
          <li key={version.id}>
            v{version.version} —{" "}
            {version.file_url ? (
              <a href={version.file_url} target="_blank" rel="noreferrer">
                {version.file_name}
              </a>
            ) : (
              version.file_name
            )}{" "}
            ({formatSize(version.size)}) {version.notes && <em> — {version.notes}</em>}
          </li>
        ))}
      </ul>
      <form onSubmit={handleUpload} className="inline-form-row">
        <input type="file" onChange={(e) => setFile(e.target.files?.[0] ?? null)} required />
        <input
          placeholder="Notas (opcional)"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
        <button type="submit" disabled={uploading || !file}>
          {uploading ? "Enviando..." : "Enviar nova versão"}
        </button>
      </form>
      {uploadError && <p className="form-error">{uploadError}</p>}
    </div>
  );
}
