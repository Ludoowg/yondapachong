import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { setUnauthorizedHandler, tokenStore } from '../api/client';
import { api, queryKeys } from '../api/endpoints';
import type { LoginInput, RegisterInput, User } from '../api/types';

interface AuthValue {
  token: string | null;
  user: User | undefined;
  /** True when the user was signed out because the API answered 401. */
  sessionExpired: boolean;
  login: (input: LoginInput) => Promise<void>;
  register: (input: RegisterInput) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [token, setToken] = useState<string | null>(() => tokenStore.get());
  const [sessionExpired, setSessionExpired] = useState(false);

  const clearSession = useCallback(() => {
    tokenStore.clear();
    setToken(null);
    queryClient.clear();
  }, [queryClient]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (!tokenStore.get()) return;
      setSessionExpired(true);
      clearSession();
    });
  }, [clearSession]);

  const { data: user } = useQuery({
    queryKey: queryKeys.me,
    queryFn: api.me,
    enabled: token !== null,
    staleTime: Infinity,
  });

  const login = useCallback(async (input: LoginInput) => {
    const { access_token } = await api.login(input);
    tokenStore.set(access_token);
    setSessionExpired(false);
    setToken(access_token);
  }, []);

  const register = useCallback(
    async (input: RegisterInput) => {
      await api.register(input);
      await login({ email: input.email, password: input.password });
    },
    [login],
  );

  const logout = useCallback(() => {
    setSessionExpired(false);
    clearSession();
  }, [clearSession]);

  const value = useMemo(
    () => ({ token, user, sessionExpired, login, register, logout }),
    [token, user, sessionExpired, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside <AuthProvider>');
  return value;
}
