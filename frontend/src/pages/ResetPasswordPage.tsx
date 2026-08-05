import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiClient } from "../api/client";
import { subdomainFromHostname, tenantStorage } from "../api/tenant";
import { extractApiError } from "../api/errors";

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const uid = searchParams.get("uid");
  const token = searchParams.get("token");

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    // O link do e-mail já aponta pro subdomínio certo (ver
    // users/services.py) — usa o host da própria página, não depende do
    // que já estava salvo (o link pode ser aberto num navegador novo).
    tenantStorage.set(subdomainFromHostname(window.location.hostname));
  }, []);

  if (!uid || !token) {
    return (
      <div className="auth-page">
        <div className="auth-form">
          <h1>Link inválido</h1>
          <p>Este link de redefinição de senha está incompleto ou é inválido.</p>
          <p>
            <Link to="/forgot-password">Solicitar um novo link</Link>
          </p>
        </div>
      </div>
    );
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);

    if (newPassword !== confirmPassword) {
      setError("As senhas não coincidem.");
      return;
    }

    setSubmitting(true);
    try {
      await apiClient.post("/auth/password-reset/confirm/", {
        uid,
        token,
        new_password: newPassword,
      });
      setDone(true);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  if (done) {
    return (
      <div className="auth-page">
        <div className="auth-form">
          <h1>Senha definida</h1>
          <p>Sua senha foi definida com sucesso. Você já pode entrar.</p>
          <p>
            <Link to="/login">Ir para o login</Link>
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="auth-page">
      <form onSubmit={handleSubmit} className="auth-form">
        <h1>Definir senha</h1>
        <label>
          Nova senha
          <input
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
          />
        </label>
        <label>
          Confirmar nova senha
          <input
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            required
          />
        </label>
        {error && <p className="form-error">{error}</p>}
        <button type="submit" disabled={submitting}>
          {submitting ? "Salvando..." : "Definir senha"}
        </button>
      </form>
    </div>
  );
}
