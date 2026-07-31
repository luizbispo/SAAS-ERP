import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiClient } from "../api/client";
import { tenantStorage } from "../api/tenant";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";

export function RegisterPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [subdomain, setSubdomain] = useState(tenantStorage.get() ?? "");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (password !== confirmPassword) {
      setError("As senhas não coincidem.");
      return;
    }

    const cleanSubdomain = subdomain.trim().toLowerCase();
    setSubmitting(true);
    try {
      tenantStorage.set(cleanSubdomain);
      await apiClient.post("/auth/register/", {
        email,
        password,
        full_name: fullName,
      });
      // Registro não devolve tokens (só cria o usuário) — login em seguida.
      await login(cleanSubdomain, email, password);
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
        <h1>Criar conta</h1>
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
          Nome completo
          <input
            type="text"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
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
        <label>
          Confirmar senha
          <input
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
          />
        </label>
        {error && <p className="form-error">{error}</p>}
        <button type="submit" disabled={submitting}>
          {submitting ? "Criando..." : "Criar conta"}
        </button>
        <p>
          Já tem uma conta? <Link to="/login">Entrar</Link>
        </p>
        <p>
          Quer cadastrar um novo escritório? <Link to="/signup">Criar escritório</Link>
        </p>
      </form>
    </div>
  );
}
