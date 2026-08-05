import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { apiClient } from "../api/client";
import { tenantStorage } from "../api/tenant";
import { extractApiError } from "../api/errors";

export function ForgotPasswordPage() {
  const [subdomain, setSubdomain] = useState(tenantStorage.get() ?? "");
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      tenantStorage.set(subdomain.trim().toLowerCase());
      await apiClient.post("/auth/password-reset/", { email });
      setSent(true);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  if (sent) {
    return (
      <div className="auth-page">
        <div className="auth-form">
          <h1>Verifique seu e-mail</h1>
          <p>
            Se o e-mail existir no escritório informado, enviamos um link para
            redefinir a senha.
          </p>
          <p>
            <Link to="/login">Voltar para o login</Link>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="auth-page">
      <form onSubmit={handleSubmit} className="auth-form">
        <h1>Esqueci minha senha</h1>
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
        {error && <p className="form-error">{error}</p>}
        <button type="submit" disabled={submitting}>
          {submitting ? "Enviando..." : "Enviar link de redefinição"}
        </button>
        <p>
          Lembrou a senha? <Link to="/login">Entrar</Link>
        </p>
      </form>
    </div>
  );
}
