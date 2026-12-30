import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../api/client';
import type { RoleName, TokenResponse, User } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  hasRole: (...roles: RoleName[]) => boolean;
  getDefaultHome: () => string;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: { email: string; password: string; first_name: string; last_name: string; phone?: string }) => Promise<User>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function resolveHomeForRoles(roles: RoleName[]): string {
  if (roles.includes('SUPER_ADMIN') || roles.includes('INSTITUTION_ADMIN') || roles.includes('ADMISSION_OFFICER')) return '/admin';
  if (roles.includes('REVIEWER')) return '/reviewer';
  if (roles.includes('COUNSELOR')) return '/counselor';
  if (roles.includes('FINANCIAL_AID_OFFICER')) return '/financial-aid';
  if (roles.includes('RECRUITMENT_MANAGER')) return '/recruitment';
  return '/student';
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    try {
      const saved = localStorage.getItem('edusage_user');
      return saved ? (JSON.parse(saved) as User) : null;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(Boolean(localStorage.getItem('edusage_access_token')));

  const saveSession = (data: TokenResponse) => {
    localStorage.setItem('edusage_access_token', data.access_token);
    localStorage.setItem('edusage_refresh_token', data.refresh_token);
    localStorage.setItem('edusage_user', JSON.stringify(data.user));
    setUser(data.user);
  };

  const refreshUser = async () => {
    const token = localStorage.getItem('edusage_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<User>('/auth/me');
      setUser(data);
      localStorage.setItem('edusage_user', JSON.stringify(data));
    } catch {
      localStorage.removeItem('edusage_access_token');
      localStorage.removeItem('edusage_refresh_token');
      localStorage.removeItem('edusage_user');
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string): Promise<User> => {
    const { data } = await api.post<TokenResponse>('/auth/login', { email, password });
    saveSession(data);
    return data.user;
  };

  const register = async (payload: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    phone?: string;
  }): Promise<User> => {
    const { data } = await api.post<TokenResponse>('/auth/register', payload);
    saveSession(data);
    return data.user;
  };

  const logout = () => {
    api.post('/auth/logout').catch(() => undefined);
    localStorage.removeItem('edusage_access_token');
    localStorage.removeItem('edusage_refresh_token');
    localStorage.removeItem('edusage_user');
    setUser(null);
  };

  const hasRole = (...roles: RoleName[]) => {
    if (!user) return false;
    if (user.roles.includes('SUPER_ADMIN')) return true;
    return roles.some((r) => user.roles.includes(r));
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        hasRole,
        getDefaultHome: () => (user ? resolveHomeForRoles(user.roles) : '/login'),
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
