import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../auth/context';
import { errorMessage } from '../../lib/api';
import AuthCard from './AuthCard';
import Field from './Field';

const Login: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? '/conta';

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    setBusy(true);
    try {
      await login(email, password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthCard title="Entrar na sua conta">
      <form className="auth-form" onSubmit={submit}>
        <Field label="Seu e-mail" icon="fa-envelope" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field label="Sua senha" icon="fa-lock" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <p className="auth-error" role="alert">{error}</p>}
        <button type="submit" className="auth-button" disabled={busy}>{busy ? 'Entrando...' : 'Entrar'}</button>
      </form>
      <p className="auth-switch"><Link to="/esqueci-senha">Esqueci minha senha</Link></p>
      <p className="auth-switch">Não tem uma conta? <Link to="/cadastro">Cadastre-se</Link></p>
    </AuthCard>
  );
};

export default Login;
