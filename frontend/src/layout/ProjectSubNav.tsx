import { NavLink } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { isClient } from "../auth/roles";

export function ProjectSubNav({ projectId }: { projectId: number }) {
  const { user } = useAuth();
  const base = `/projects/${projectId}`;

  return (
    <nav className="project-subnav">
      <NavLink to={base} end>
        Visão geral
      </NavLink>
      <NavLink to={`${base}/documents`}>Documentos</NavLink>
      <NavLink to={`${base}/budgets`}>Orçamentos</NavLink>
      {!isClient(user) && <NavLink to={`${base}/timesheets`}>Horas</NavLink>}
    </nav>
  );
}
