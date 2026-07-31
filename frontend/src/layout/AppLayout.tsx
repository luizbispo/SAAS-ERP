import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { isManagement } from "../auth/roles";

export function AppLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <header className="app-header">
        <Link to="/" className="app-brand">
          SAAS-ERP
        </Link>
        <div className="app-header-user">
          {isManagement(user) && <Link to="/admin/users">Usuários</Link>}
          <Link to="/profile">
            {user?.full_name || user?.email} · {user?.role}
          </Link>
          <button onClick={logout}>Sair</button>
        </div>
      </header>
      <main className="app-content">
        <Outlet />
      </main>
    </div>
  );
}
