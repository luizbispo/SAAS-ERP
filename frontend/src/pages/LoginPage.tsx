import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { tenantStorage } from "../api/tenant";
import { extractApiError } from "../api/errors";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [subdomain, setSubdomain] = useState(tenantStorage.get() ?? "");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(subdomain.trim().toLowerCase(), email, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <form onSubmit={handleSubmit} className="auth-form">
        <h1>Entrar</h1>
        <label>
          Subdomínio do escritório
          <input
            type="text"
            value={subdomain}
            onChange={(e) => setSubdomain(e.target.value)}
            placeholder="ex: acme"
            required
          />
        </label>
        <label>
          E-mail
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label>
          Senha
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        {error && <p className="form-error">{error}</p>}
        <button type="submit" disabled={submitting}>
          {submitting ? "Entrando..." : "Entrar"}
        </button>
        <p>
          <Link to="/forgot-password">Esqueci minha senha</Link>
        </p>
        <p>
          Seu escritório já existe mas você não tem conta?{" "}
          <Link to="/register">Criar conta</Link>
        </p>
        <p>
          Ainda não tem um escritório cadastrado? <Link to="/signup">Criar agora</Link>
        </p>
      </form>
    </div>
  );
}
