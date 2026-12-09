import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, errorMessage } from '../../lib/api';
import AuthCard from './AuthCard';
import Field from './Field';

function todayLocal(): string {
  const now = new Date();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${month}-${day}`;
}

const Cadastro: React.FC = () => {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [birthDate, setBirthDate] = useState('');
  const [declareAdult, setDeclareAdult] = useState(false);
  const [acceptTerms, setAcceptTerms] = useState(false);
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
      await api('/auth/register', {
        method: 'POST',
        body: {
          full_name: fullName,
          email,
          password,
          birth_date: birthDate,
          declare_adult: declareAdult,
          accept_terms: acceptTerms,
        },
      });
      setDone(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (done) {
    return (
      <AuthCard title="Verifique seu e-mail">
        <p className="auth-info" role="status">
          Se o cadastro for possível, enviamos uma mensagem para o e-mail informado com as próximas
          instruções. Depois de confirmar o e-mail, você já pode entrar.
        </p>
        <p className="auth-switch"><Link to="/login">Ir para o login</Link></p>
      </AuthCard>
    );
  }

  return (
    <AuthCard title="Criar sua conta">
      <form className="auth-form" onSubmit={submit}>
        <Field label="Seu nome completo" icon="fa-user" type="text" autoComplete="name" required minLength={2} maxLength={120} value={fullName} onChange={(e) => setFullName(e.target.value)} />
        <Field label="Seu e-mail" icon="fa-envelope" type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <Field label="Crie uma senha (mínimo 10 caracteres)" icon="fa-lock" type="password" autoComplete="new-password" required minLength={10} maxLength={128} value={password} onChange={(e) => setPassword(e.target.value)} />
        <Field label="Confirme sua senha" icon="fa-lock" type="password" autoComplete="new-password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        <Field label="Data de nascimento" icon="fa-calendar" type="date" autoComplete="bday" required max={todayLocal()} value={birthDate} onChange={(e) => setBirthDate(e.target.value)} />
        <div className="auth-options">
          <label className="checkbox-container">
            <input type="checkbox" required checked={declareAdult} onChange={(e) => setDeclareAdult(e.target.checked)} />
            <span className="checkmark" />
            Declaro que tenho 18 anos ou mais
          </label>
        </div>
        <div className="auth-options">
          <label className="checkbox-container">
            <input type="checkbox" required checked={acceptTerms} onChange={(e) => setAcceptTerms(e.target.checked)} />
            <span className="checkmark" />
            Aceito os termos de uso e a política de privacidade
          </label>
        </div>
        {error && <p className="auth-error" role="alert">{error}</p>}
        <button type="submit" className="auth-button" disabled={busy}>{busy ? 'Criando...' : 'Criar conta'}</button>
      </form>
      <p className="auth-switch">Já tem uma conta? <Link to="/login">Faça login</Link></p>
    </AuthCard>
  );
};

export default Cadastro;
