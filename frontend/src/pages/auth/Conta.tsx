import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth, type User } from '../../auth/context';
import { api, errorMessage } from '../../lib/api';
import Field from './Field';

interface Feedback {
  kind: 'ok' | 'error';
  text: string;
}

const FeedbackLine: React.FC<{ feedback: Feedback | null }> = ({ feedback }) =>
  feedback ? (
    <p className={feedback.kind === 'ok' ? 'auth-info' : 'auth-error'} role={feedback.kind === 'ok' ? 'status' : 'alert'}>
      {feedback.text}
    </p>
  ) : null;

const Conta: React.FC = () => {
  const { user, setUser, logout } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [profileFeedback, setProfileFeedback] = useState<Feedback | null>(null);
  const [verifyFeedback, setVerifyFeedback] = useState<Feedback | null>(null);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [passwordFeedback, setPasswordFeedback] = useState<Feedback | null>(null);
  const [deletePassword, setDeletePassword] = useState('');
  const [deleteFeedback, setDeleteFeedback] = useState<Feedback | null>(null);

  if (!user) return null;

  const saveProfile = async (event: React.FormEvent) => {
    event.preventDefault();
    try {
      setUser(await api<User>('/users/me', { method: 'PATCH', body: { full_name: fullName } }));
      setProfileFeedback({ kind: 'ok', text: 'Nome atualizado.' });
    } catch (err) {
      setProfileFeedback({ kind: 'error', text: errorMessage(err) });
    }
  };

  const resendVerification = async () => {
    try {
      await api('/auth/resend-verification', { method: 'POST', body: { email: user.email } });
      setVerifyFeedback({ kind: 'ok', text: 'Se o e-mail ainda não foi confirmado, enviamos um novo link.' });
    } catch (err) {
      setVerifyFeedback({ kind: 'error', text: errorMessage(err) });
    }
  };

  const changePassword = async (event: React.FormEvent) => {
    event.preventDefault();
    try {
      await api('/users/me/change-password', {
        method: 'POST',
        body: { current_password: currentPassword, new_password: newPassword },
      });
      setCurrentPassword('');
      setNewPassword('');
      setPasswordFeedback({ kind: 'ok', text: 'Senha alterada. Os outros dispositivos foram desconectados.' });
    } catch (err) {
      setPasswordFeedback({ kind: 'error', text: errorMessage(err) });
    }
  };

  const deleteAccount = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!window.confirm('Excluir sua conta e todos os dados vinculados? Esta ação não pode ser desfeita.')) return;
    try {
      await api('/users/me/delete', { method: 'POST', body: { password: deletePassword } });
      setUser(null);
      navigate('/', { replace: true });
    } catch (err) {
      setDeleteFeedback({ kind: 'error', text: errorMessage(err) });
    }
  };

  return (
    <main className="main-content auth-page">
      <div className="account-stack">
        <section className="auth-modal-content">
          <h2 className="auth-title">Minha conta</h2>
          <p className="account-email">{user.email}</p>
          {!user.email_verified && (
            <div className="auth-warning">
              <p>Seu e-mail ainda não foi confirmado. Alguns recursos exigem confirmação.</p>
              <button type="button" className="auth-button secondary" onClick={resendVerification}>Reenviar link de confirmação</button>
              <FeedbackLine feedback={verifyFeedback} />
            </div>
          )}
          <form className="auth-form" onSubmit={saveProfile}>
            <Field label="Seu nome completo" icon="fa-user" type="text" required minLength={2} maxLength={120} value={fullName} onChange={(e) => setFullName(e.target.value)} />
            <FeedbackLine feedback={profileFeedback} />
            <button type="submit" className="auth-button">Salvar nome</button>
          </form>
          <p className="auth-switch"><button type="button" className="link-button" onClick={() => void logout().then(() => navigate('/'))}>Sair</button></p>
        </section>

        <section className="auth-modal-content">
          <h3 className="account-heading">Alterar senha</h3>
          <form className="auth-form" onSubmit={changePassword}>
            <Field label="Senha atual" icon="fa-lock" type="password" autoComplete="current-password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
            <Field label="Nova senha (mínimo 10 caracteres)" icon="fa-lock" type="password" autoComplete="new-password" required minLength={10} maxLength={128} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
            <FeedbackLine feedback={passwordFeedback} />
            <button type="submit" className="auth-button">Alterar senha</button>
          </form>
        </section>

        <section className="auth-modal-content">
          <h3 className="account-heading">Excluir conta</h3>
          <p>A exclusão remove sua conta, sessões e dados vinculados. Confirme com sua senha.</p>
          <form className="auth-form" onSubmit={deleteAccount}>
            <Field label="Sua senha" icon="fa-lock" type="password" autoComplete="current-password" required value={deletePassword} onChange={(e) => setDeletePassword(e.target.value)} />
            <FeedbackLine feedback={deleteFeedback} />
            <button type="submit" className="auth-button danger">Excluir minha conta</button>
          </form>
        </section>
      </div>
    </main>
  );
};

export default Conta;
