import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from './context';

const RequireAuth: React.FC = () => {
  const { user } = useAuth();
  const location = useLocation();

  if (user === undefined) {
    return (
      <main className="main-content auth-page">
        <p role="status">Carregando...</p>
      </main>
    );
  }
  if (user === null) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }
  return <Outlet />;
};

export default RequireAuth;
