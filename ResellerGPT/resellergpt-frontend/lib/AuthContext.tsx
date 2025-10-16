'use client';
import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { authAPI, User } from './auth';

interface AuthContextType {
    user: User | null;
    isAuthenticated: boolean;
    isLoading: boolean;
    login: (email: string, password: string) => Promise<{ success: boolean; error?: string; showAccountDialog?: boolean }>;
    logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
    children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [user, setUser] = useState<User | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        // Check if user is already logged in on app start
        const currentUser = authAPI.getCurrentUser();
        setUser(currentUser);
        setIsLoading(false);
    }, []);

    const login = async (email: string, password: string) => {
        try {
            const response = await authAPI.login(email, password);
            if (response.success && response.user) {
                const computedUser: User = {
                    ...response.user,
                    name: response.user.first_name && response.user.last_name
                        ? `${response.user.first_name} ${response.user.last_name}`.trim()
                        : response.user.username || response.user.email || 'User'
                };
                setUser(computedUser);
                return { success: true };
            } else {
                return {
                    success: false,
                    error: response.message || 'Login failed',
                    showAccountDialog: response.showAccountDialog || false
                };
            }
        } catch (error) {
            return {
                success: false,
                error: 'Network error. Please try again.',
                showAccountDialog: true // Show dialog for network errors too
            };
        }
    };

    const logout = async () => {
        await authAPI.logout();
        setUser(null);
        // Notify app of logout so listeners can react (e.g., collapse sidebar, clear messages)
        if (typeof window !== 'undefined') {
            try {
                window.dispatchEvent(new CustomEvent('user-logged-out'));
            } catch (_) {
                // no-op
            }
        }
    };

    // Listen for authentication errors from API calls
    useEffect(() => {
        const handleAuthError = async (event: Event) => {
            const customEvent = event as CustomEvent;
            console.log('🔒 Authentication error detected:', customEvent.detail);
            console.log('🚪 Automatically logging out user due to session issues');
            await logout();
        };

        window.addEventListener('auth-error', handleAuthError);
        return () => {
            window.removeEventListener('auth-error', handleAuthError);
        };
    }, [logout]);

    const value: AuthContextType = {
        user,
        isAuthenticated: !!user,
        isLoading,
        login,
        logout,
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = (): AuthContextType => {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
}; 