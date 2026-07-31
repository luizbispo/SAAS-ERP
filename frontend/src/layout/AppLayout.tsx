import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export function AppLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <header className="app-header">
        <Link to="/" className="app-brand">
          SAAS-ERP
        </Link>
        <div className="app-header-user">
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
