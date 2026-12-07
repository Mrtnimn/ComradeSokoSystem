import { useCallback, useEffect, useState } from 'react';
import { fetchMe, loginUser, registerUser, updateMe } from '../api/auth';
import {
  clearTokens,
  getStoredRefreshToken,
  refreshAccessToken,
  setAuthFailureHandler,
  setTokens,
} from '../api/client';
import { AuthContext } from './useAuth';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  // Synchronous check so ProtectedRoute never redirects before hydration starts.
  const [isLoading, setIsLoading] = useState(() => Boolean(getStoredRefreshToken()));
  const [hydrationError, setHydrationError] = useState(false);

  const hydrateSession = useCallback(async (isActiveCheck) => {
    try {
      const access = await refreshAccessToken();
      if (!isActiveCheck()) {
        return;
      }
      if (!access) {
        setUser(null);
        setIsLoading(false);
        return;
      }
      const me = await fetchMe();
      if (!isActiveCheck()) {
        return;
      }
      setUser(me);
      setHydrationError(false);
      setIsLoading(false);
    } catch {
      // Network/timeout/5xx: keep stored refresh token and offer retry instead of logging out.
      if (isActiveCheck()) {
        setHydrationError(true);
        setIsLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    let isActive = true;
    const unregister = setAuthFailureHandler(() => {
      if (isActive) {
        setUser(null);
        setHydrationError(false);
        setIsLoading(false);
      }
    });

    if (getStoredRefreshToken()) {
      Promise.resolve().then(() => {
        if (isActive) {
          hydrateSession(() => isActive);
        }
      });
    }

    return () => {
      isActive = false;
      unregister();
    };
  }, [hydrateSession]);

  const login = useCallback(async ({ email, password }) => {
    const tokens = await loginUser({ email, password });
    setTokens({ access: tokens.access, refresh: tokens.refresh });
    const me = await fetchMe();
    setUser(me);
    setHydrationError(false);
    setIsLoading(false);
    return me;
  }, []);

  const register = useCallback(async (payload) => {
    // /auth/register/ returns 201 { user, access, refresh } directly.
    const data = await registerUser(payload);
    setTokens({ access: data.access, refresh: data.refresh });
    setUser(data.user);
    setHydrationError(false);
    setIsLoading(false);
    return data.user;
  }, []);

  const logout = useCallback(() => {
    clearTokens();
    setUser(null);
    setHydrationError(false);
    setIsLoading(false);
  }, []);

  const updateProfile = useCallback(async (payload) => {
    const updated = await updateMe(payload);
    setUser(updated);
    return updated;
  }, []);

  const retryHydration = useCallback(() => {
    if (!getStoredRefreshToken()) {
      setUser(null);
      setHydrationError(false);
      setIsLoading(false);
      return;
    }
    setIsLoading(true);
    setHydrationError(false);
    hydrateSession(() => true);
  }, [hydrateSession]);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isLoading,
        hydrationError,
        login,
        register,
        logout,
        updateProfile,
        retryHydration,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
