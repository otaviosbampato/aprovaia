import React, { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '../../auth/context';
import { api, errorMessage } from '../../lib/api';
import AuthCard from './AuthCard';

type Status = 'loading' | 'ok' | 'error';

const VerificarEmail: React.FC = () => {
  const [params] = useSearchParams();
  const token = params.get('token') ?? '';
  const { refresh } = useAuth();
  const [status, setStatus] = useState<Status>(token ? 'loading' : 'error');
  const [message, setMessage] = useState(token ? '' : 'Link inválido.');
  const started = useRef(false);

  useEffect(() => {
    // O token é de uso único: evita consumir duas vezes no StrictMode do desenvolvimento.
    if (!token || started.current) return;
    started.current = true;
    api('/auth/verify-email', { method: 'POST', body: { token } })
      .then(() => {
        setStatus('ok');
        return refresh();
      })
      .catch((err) => {
        setStatus('error');
        setMessage(errorMessage(err));
      });
  }, [token, refresh]);

  return (
    <AuthCard title="Confirmação de e-mail">
      {status === 'loading' && <p role="status">Confirmando...</p>}
      {status === 'ok' && <p className="auth-info" role="status">E-mail confirmado com sucesso.</p>}
      {status === 'error' && <p className="auth-error" role="alert">{message}</p>}
      <p className="auth-switch"><Link to="/login">Ir para o login</Link></p>
    </AuthCard>
  );
};

export default VerificarEmail;
