import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errorMessage } from '../../lib/api';
import AuthCard from './AuthCard';
import Field from './Field';

const EsqueciSenha: React.FC = () => {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await api('/auth/forgot-password', { method: 'POST', body: { email } });
      setDone(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthCard title="Recuperar senha">
      {done ? (
        <p className="auth-info" role="status">
          Se houver uma conta com este e-mail, enviamos um link para redefinir a senha. Ele vale por 1 hora.
        </p>
      ) : (
        <form className="auth-form" onSubmit={submit}>
          <Field label="Seu e-mail" icon="fa-envelope" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          {error && <p className="auth-error" role="alert">{error}</p>}
          <button type="submit" className="auth-button" disabled={busy}>{busy ? 'Enviando...' : 'Enviar link'}</button>
        </form>
      )}
      <p className="auth-switch"><Link to="/login">Voltar ao login</Link></p>
    </AuthCard>
  );
};

export default EsqueciSenha;
