import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { api, ApiError } from '../lib/api';
import { AuthContext, type AuthContextValue, type User } from './context';

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null | undefined>(undefined);

  const refresh = useCallback(async () => {
    try {
      setUser(await api<User>('/users/me'));
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status < 500) {
        setUser(null);
      } else {
        // API indisponível: não afirma que a sessão acabou, apenas deixa sem usuário carregado.
        setUser((current) => current ?? null);
      }
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const login = useCallback(async (email: string, password: string) => {
    const loggedIn = await api<User>('/auth/login', { method: 'POST', body: { email, password } });
    setUser(loggedIn);
    return loggedIn;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api('/auth/logout', { method: 'POST' });
    } finally {
      setUser(null);
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, login, logout, setUser, refresh }),
    [user, login, logout, refresh],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
