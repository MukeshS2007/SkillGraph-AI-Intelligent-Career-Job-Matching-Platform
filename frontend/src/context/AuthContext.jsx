import React, { createContext, useContext, useState, useEffect } from 'react';
import { authApi } from '../api/auth';
import { getErrorMessage } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('skillgraph_token'));
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function loadUser() {
      const storedToken = localStorage.getItem('skillgraph_token');
      if (!storedToken) {
        setIsLoading(false);
        return;
      }
      try {
        const userData = await authApi.getMe();
        setUser(userData);
      } catch (err) {
        console.error('Session validation failed:', err);
        localStorage.removeItem('skillgraph_token');
        localStorage.removeItem('skillgraph_user');
        setUser(null);
        setToken(null);
      } finally {
        setIsLoading(false);
      }
    }

    loadUser();

    const handleAuthExpired = () => {
      setUser(null);
      setToken(null);
    };

    window.addEventListener('skillgraph_auth_expired', handleAuthExpired);
    return () => window.removeEventListener('skillgraph_auth_expired', handleAuthExpired);
  }, []);

  const login = async (email, password) => {
    try {
      const data = await authApi.login(email, password);
      localStorage.setItem('skillgraph_token', data.access_token);
      setToken(data.access_token);
      const userData = await authApi.getMe();
      setUser(userData);
      localStorage.setItem('skillgraph_user', JSON.stringify(userData));
      return { success: true };
    } catch (error) {
      return { success: false, error: getErrorMessage(error) };
    }
  };

  const register = async ({ email, password, full_name }) => {
    try {
      await authApi.register({ email, password, full_name });
      // Automatically log in after registration
      return await login(email, password);
    } catch (error) {
      return { success: false, error: getErrorMessage(error) };
    }
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch (err) {
      // Ignore network errors on logout
    } finally {
      localStorage.removeItem('skillgraph_token');
      localStorage.removeItem('skillgraph_user');
      setUser(null);
      setToken(null);
    }
  };

  const updateUserProfile = (updatedUser) => {
    setUser(updatedUser);
    localStorage.setItem('skillgraph_user', JSON.stringify(updatedUser));
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token && !!user,
        isLoading,
        login,
        register,
        logout,
        updateUserProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
