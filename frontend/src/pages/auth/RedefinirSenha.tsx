import React, { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api, errorMessage } from '../../lib/api';
import AuthCard from './AuthCard';
import Field from './Field';

const RedefinirSenha: React.FC = () => {
  const [params] = useSearchParams();
  const token = params.get('token') ?? '';
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    if (password !== confirm) {
      setError('As senhas não coincidem.');
      return;
    }
    setBusy(true);
    try {
      await api('/auth/reset-password', { method: 'POST', body: { token, new_password: password } });
      setDone(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (!token) {
    return (
      <AuthCard title="Redefinir senha">
        <p className="auth-error" role="alert">Link inválido. Solicite um novo link de recuperação.</p>
        <p className="auth-switch"><Link to="/esqueci-senha">Solicitar novo link</Link></p>
      </AuthCard>
    );
  }

  return (
    <AuthCard title="Redefinir senha">
      {done ? (
        <>
          <p className="auth-info" role="status">Senha alterada. Todas as sessões anteriores foram encerradas.</p>
          <p className="auth-switch"><Link to="/login">Entrar</Link></p>
        </>
      ) : (
        <form className="auth-form" onSubmit={submit}>
          <Field label="Nova senha (mínimo 10 caracteres)" icon="fa-lock" type="password" autoComplete="new-password" required minLength={10} maxLength={128} value={password} onChange={(e) => setPassword(e.target.value)} />
          <Field label="Confirme a nova senha" icon="fa-lock" type="password" autoComplete="new-password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />
          {error && <p className="auth-error" role="alert">{error}</p>}
          <button type="submit" className="auth-button" disabled={busy}>{busy ? 'Salvando...' : 'Salvar nova senha'}</button>
        </form>
      )}
    </AuthCard>
  );
};

export default RedefinirSenha;
