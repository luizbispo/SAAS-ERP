import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { Project } from "../types";

export function useProject(projectId: string | undefined) {
  const [project, setProject] = useState<Project | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(() => {
    if (!projectId) return;
    setLoading(true);
    apiClient
      .get<Project>(`/projects/${projectId}/`)
      .then(({ data }) => setProject(data))
      .catch(() => setError("Não foi possível carregar o projeto."))
      .finally(() => setLoading(false));
  }, [projectId]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { project, loading, error, reload };
}
