import { useState, type FormEvent } from "react";
import { apiClient } from "../api/client";
import { extractApiError } from "../api/errors";
import { useAuth } from "../auth/AuthContext";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [profileError, setProfileError] = useState<string | null>(null);
  const [profileSuccess, setProfileSuccess] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);

  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [passwordSuccess, setPasswordSuccess] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  if (!user) return null;

  const handleSaveProfile = async (event: FormEvent) => {
    event.preventDefault();
    setProfileError(null);
    setProfileSuccess(false);
    setSavingProfile(true);
    try {
      await apiClient.patch("/users/me/", { full_name: fullName, email });
      await refreshUser();
      setProfileSuccess(true);
    } catch (err) {
      setProfileError(extractApiError(err));
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (event: FormEvent) => {
    event.preventDefault();
    setPasswordError(null);
    setPasswordSuccess(false);

    if (newPassword !== confirmPassword) {
      setPasswordError("As senhas não coincidem.");
      return;
    }

    setSavingPassword(true);
    try {
      await apiClient.post("/users/me/password/", {
        old_password: oldPassword,
        new_password: newPassword,
      });
      setOldPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordSuccess(true);
    } catch (err) {
      setPasswordError(extractApiError(err));
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div>
      <h1>Meu perfil</h1>

      <section className="card">
        <h2>Meus dados</h2>
        <form onSubmit={handleSaveProfile} className="inline-form">
          <label>
            Nome completo
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </label>
          <label>
            E-mail
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label>
            Papel
            <input value={user.role} disabled />
          </label>
          {profileError && <p className="form-error">{profileError}</p>}
          {profileSuccess && <p className="form-success">Dados atualizados.</p>}
          <button type="submit" disabled={savingProfile}>
            {savingProfile ? "Salvando..." : "Salvar"}
          </button>
        </form>
      </section>

      <section className="card">
        <h2>Alterar senha</h2>
        <form onSubmit={handleChangePassword} className="inline-form">
          <label>
            Senha atual
            <input
              type="password"
              value={oldPassword}
              onChange={(e) => setOldPassword(e.target.value)}
              required
            />
          </label>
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
          {passwordError && <p className="form-error">{passwordError}</p>}
          {passwordSuccess && <p className="form-success">Senha alterada com sucesso.</p>}
          <button type="submit" disabled={savingPassword}>
            {savingPassword ? "Salvando..." : "Alterar senha"}
          </button>
        </form>
      </section>
    </div>
  );
}
