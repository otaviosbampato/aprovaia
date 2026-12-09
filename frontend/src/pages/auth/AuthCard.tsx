import React from 'react';

interface AuthCardProps {
  title: string;
  children: React.ReactNode;
}

const AuthCard: React.FC<AuthCardProps> = ({ title, children }) => (
  <main className="main-content auth-page">
    <div className="auth-card auth-modal-content">
      <h2 className="auth-title">{title}</h2>
      {children}
    </div>
  </main>
);

export default AuthCard;
