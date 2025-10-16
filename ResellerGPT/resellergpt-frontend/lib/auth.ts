interface LoginRequest {
    email: string;
    password: string;
}

interface LoginResponse {
    success: boolean;
    message: string;
    session_id?: string;
    user?: {
        user_id: string;
        email: string;
        username?: string;
        first_name?: string;
        last_name?: string;
        image?: string;
        preferences?: any;
        marketplace_connections?: any[];
        psk_accounts?: any[];
        stats?: any;
    };
    expires_at?: string;
    showAccountDialog?: boolean; // Flag to show account creation dialog
}

interface User {
    user_id: string;
    email: string;
    username?: string;
    first_name?: string;
    last_name?: string;
    name?: string; // Computed from first_name + last_name
    image?: string;
}

class AuthAPI {
    private baseUrl: string;

    constructor() {
        this.baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    }

    async login(email: string, password: string): Promise<LoginResponse> {
        const maxAttempts = 3;
        let lastError: any = null;

        for (let attempt = 1; attempt <= maxAttempts; attempt++) {
            try {
                const response = await fetch(`${this.baseUrl}/auth/login`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    credentials: 'include', // Include cookies for session-based auth
                    body: JSON.stringify({ email, password } as LoginRequest),
                });

                const data: LoginResponse = await response.json();

                // Check for HTTP error status
                if (!response.ok) {
                    // Authentication failed - this should trigger retry
                    if (attempt < maxAttempts) {
                        // Wait before retrying for auth failures too
                        const delay = Math.pow(2, attempt - 1) * 1000; // 1s, 2s, 4s
                        await new Promise(resolve => setTimeout(resolve, delay));
                        continue; // Continue to next attempt
                    } else {
                        // All attempts failed for authentication
                        return {
                            success: false,
                            message: data.message || 'Invalid username or password',
                            showAccountDialog: true
                        };
                    }
                }

                if (data.success && data.user) {
                    // Create computed name from first_name and last_name
                    const computedUser: User = {
                        ...data.user,
                        name: data.user.first_name && data.user.last_name
                            ? `${data.user.first_name} ${data.user.last_name}`.trim()
                            : data.user.username || data.user.email || 'User'
                    };

                    // Store user data in localStorage (session is handled via httpOnly cookies)
                    localStorage.setItem('user', JSON.stringify(computedUser));
                    localStorage.setItem('session_expires', data.expires_at || '');

                    return data;
                } else {
                    // Authentication failed with valid response
                    const shouldShowDialog = attempt >= maxAttempts;
                    return {
                        success: false,
                        message: data.message || 'Invalid username or password',
                        showAccountDialog: shouldShowDialog // Show dialog only after all attempts
                    };
                }
            } catch (error) {
                lastError = error;

                if (attempt < maxAttempts) {
                    // Wait before retrying (exponential backoff)
                    const delay = Math.pow(2, attempt - 1) * 1000; // 1s, 2s, 4s
                    await new Promise(resolve => setTimeout(resolve, delay));
                } else {
                    // All attempts failed
                    return {
                        success: false,
                        message: 'Network error. Please try again.',
                        showAccountDialog: true // Show dialog after all network attempts fail
                    };
                }
            }
        }

        // This shouldn't be reached, but just in case
        return {
            success: false,
            message: 'Login failed after maximum attempts',
            showAccountDialog: true
        };
    }

    async logout(): Promise<void> {
        try {
            // Call backend logout endpoint to clear session cookie
            await fetch(`${this.baseUrl}/auth/logout`, {
                method: 'POST',
                credentials: 'include',
            });
        } catch (error) {
            console.error('Logout error:', error);
        } finally {
            // Clear local storage regardless of backend call success
            localStorage.removeItem('user');
            localStorage.removeItem('session_expires');
        }
    }

    getCurrentUser(): User | null {
        try {
            const userStr = localStorage.getItem('user');
            return userStr ? JSON.parse(userStr) : null;
        } catch {
            return null;
        }
    }

    isAuthenticated(): boolean {
        const user = this.getCurrentUser();
        if (!user) return false;

        // Check if session has expired
        const expiresAt = localStorage.getItem('session_expires');
        if (expiresAt && new Date(expiresAt) <= new Date()) {
            this.logout();
            return false;
        }

        return true;
    }

    async checkSession(): Promise<boolean> {
        try {
            const response = await fetch(`${this.baseUrl}/auth/session`, {
                method: 'GET',
                credentials: 'include',
            });
            return response.ok;
        } catch {
            return false;
        }
    }
}

export const authAPI = new AuthAPI();
export type { User, LoginResponse }; 