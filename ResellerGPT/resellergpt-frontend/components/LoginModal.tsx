'use client';
import React, { useState, useEffect } from 'react';
import { useAuth } from '@/lib/AuthContext';
import { EyeIcon, EyeSlashIcon } from '@heroicons/react/24/outline';
import AccountDialog from './AccountDialog';

interface LoginModalProps {
    isOpen: boolean;
}

const LoginModal: React.FC<LoginModalProps> = ({ isOpen }) => {
    const [formData, setFormData] = useState({
        email: '',
        password: ''
    });
    const [errors, setErrors] = useState<string>('');
    const [isLoading, setIsLoading] = useState(false);
    const [showPassword, setShowPassword] = useState(false);
    const [showAccountDialog, setShowAccountDialog] = useState(false);

    const { login } = useAuth();

    useEffect(() => {
        if (isOpen) {
            // Reset form when modal opens
            setFormData({ email: '', password: '' });
            // Prefer persisted session-expired message over clearing
            try {
                const persisted = localStorage.getItem('session_expired_message');
                if (persisted) {
                    setErrors(persisted || 'Your session has expired. Please sign in again.');
                    localStorage.removeItem('session_expired_message');
                } else {
                    setErrors('');
                }
            } catch {
                setErrors('');
            }
        }
    }, [isOpen]);

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        const { name, value } = e.target;
        setFormData(prev => ({ ...prev, [name]: value }));
        if (errors) setErrors(''); // Clear errors when user starts typing
    };

    const validateForm = () => {
        if (!formData.email || !formData.password) {
            setErrors('Please fill in all required fields');
            return false;
        }

        if (!/\S+@\S+\.\S+/.test(formData.email)) {
            setErrors('Please enter a valid email address');
            return false;
        }

        if (formData.password.length < 6) {
            setErrors('Password must be at least 6 characters long');
            return false;
        }

        return true;
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        if (!validateForm()) return;

        setIsLoading(true);
        setErrors('');

        try {
            const result = await login(formData.email, formData.password);

            if (!result.success) {
                setErrors(result.error || 'An error occurred. Please try again.');

                // Show account dialog if indicated by the auth response
                if (result.showAccountDialog) {
                    setShowAccountDialog(true);
                }
            }
            // If successful, the AuthContext will handle the state update and modal will close
        } catch (error) {
            setErrors('Network error. Please check your connection and try again.');
        } finally {
            setIsLoading(false);
        }
    };

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 mobile-safe-area">
            {/* Blur Background Overlay */}
            <div
                className="absolute inset-0"
                style={{
                    backdropFilter: 'blur(8px)',
                    WebkitBackdropFilter: 'blur(8px)', // Safari support
                    backgroundColor: 'rgba(0, 0, 0, 0.3)', // Slight dark overlay for better contrast
                }}
            />

            {/* Modal Content */}
            <div
                className="relative bg-white rounded-lg shadow-xl w-full max-w-md mx-auto p-4 sm:p-6 md:p-8 font-roboto border border-pink-200/50 max-h-[90vh] overflow-y-auto"
                style={{
                    boxShadow: `0 25px 50px -12px rgba(214, 51, 108, 0.3), 0 0 0 1px rgba(214, 51, 108, 0.1)`
                }}
            >
                {/* Header */}
                <div className="text-center mb-8">
                    <div className="w-16 h-16 mx-auto mb-4 flex items-center justify-center">
                        <img
                            src="/favicon.ico"
                            alt="ResellerGPT Logo"
                            className="w-12 h-12"
                            onError={(e) => {
                                // Fallback to SVG if favicon fails to load
                                e.currentTarget.outerHTML = `
                                    <svg class="w-10 h-10" fill="none" stroke="#d6336c" viewBox="0 0 24 24" stroke-width="2">
                                        <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
                                    </svg>
                                `;
                            }}
                        />
                    </div>
                    <h1 className="text-2xl font-medium text-gray-800 mb-2">
                        Welcome to ResellerGPT
                    </h1>
                    <p className="text-gray-600 text-sm">
                        Sign in to continue
                    </p>
                </div>

                {/* Form */}
                <form onSubmit={handleSubmit} className="space-y-6">
                    {/* Email field */}
                    <div>
                        <label htmlFor="email" className="block text-sm font-medium text-gray-800 mb-2">
                            Email Address
                        </label>
                        <input
                            type="email"
                            id="email"
                            name="email"
                            value={formData.email}
                            onChange={handleInputChange}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none transition-colors text-gray-800"
                            style={{
                                '--tw-ring-color': '#d6336c',
                                '--tw-ring-opacity': '1',
                            } as React.CSSProperties}
                            onFocus={(e) => {
                                e.target.style.borderColor = '#d6336c';
                                e.target.style.boxShadow = `0 0 0 1px #d6336c`;
                            }}
                            onBlur={(e) => {
                                e.target.style.borderColor = '#d1d5db'; // gray-300
                                e.target.style.boxShadow = 'none';
                            }}
                            placeholder="Enter your email"
                            disabled={isLoading}
                        />
                    </div>

                    {/* Password field */}
                    <div>
                        <label htmlFor="password" className="block text-sm font-medium text-gray-800 mb-2">
                            Password
                        </label>
                        <div className="relative">
                            <input
                                type={showPassword ? "text" : "password"}
                                id="password"
                                name="password"
                                value={formData.password}
                                onChange={handleInputChange}
                                className="w-full px-3 py-2 pr-10 border border-gray-300 rounded-lg focus:outline-none transition-colors text-gray-800"
                                onFocus={(e) => {
                                    e.target.style.borderColor = '#d6336c';
                                    e.target.style.boxShadow = `0 0 0 1px #d6336c`;
                                }}
                                onBlur={(e) => {
                                    e.target.style.borderColor = '#d1d5db'; // gray-300
                                    e.target.style.boxShadow = 'none';
                                }}
                                placeholder="Enter your password"
                                disabled={isLoading}
                            />
                            <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="absolute right-3 top-2 text-gray-500 transition-colors"
                                onMouseEnter={(e) => e.currentTarget.style.color = '#d6336c'}
                                onMouseLeave={(e) => e.currentTarget.style.color = '#6b7280'} // gray-500
                                disabled={isLoading}
                            >
                                {showPassword ? (
                                    <EyeSlashIcon className="w-5 h-5" />
                                ) : (
                                    <EyeIcon className="w-5 h-5" />
                                )}
                            </button>
                        </div>
                    </div>

                    {/* Error Message */}
                    {errors && (
                        <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                            <p className="text-sm text-red-600">{errors}</p>
                        </div>
                    )}

                    {/* Submit Button */}
                    <button
                        type="submit"
                        disabled={isLoading}
                        className="w-full text-white py-2 px-4 rounded-lg font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-lg"
                        style={{
                            background: `linear-gradient(to right, #d6336c, #b82c5a)`,
                            boxShadow: `0 10px 15px -3px rgba(214, 51, 108, 0.25), 0 4px 6px -2px rgba(214, 51, 108, 0.05)`,
                        }}
                        onMouseEnter={(e) => {
                            if (!isLoading) {
                                e.currentTarget.style.background = `linear-gradient(to right, #b82c5a, #a02651)`;
                            }
                        }}
                        onMouseLeave={(e) => {
                            if (!isLoading) {
                                e.currentTarget.style.background = `linear-gradient(to right, #d6336c, #b82c5a)`;
                            }
                        }}
                        onFocus={(e) => {
                            e.currentTarget.style.boxShadow = `0 10px 15px -3px rgba(214, 51, 108, 0.25), 0 4px 6px -2px rgba(214, 51, 108, 0.05), 0 0 0 2px rgba(214, 51, 108, 0.5)`;
                        }}
                        onBlur={(e) => {
                            e.currentTarget.style.boxShadow = `0 10px 15px -3px rgba(214, 51, 108, 0.25), 0 4px 6px -2px rgba(214, 51, 108, 0.05)`;
                        }}
                    >
                        {isLoading ? (
                            <div className="flex items-center justify-center">
                                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                                Signing In...
                            </div>
                        ) : (
                            'Sign In'
                        )}
                    </button>
                </form>

                {/* Demo credentials info */}
                <div
                    className="mt-6 p-3 rounded-lg"
                    style={{
                        backgroundColor: 'rgba(214, 51, 108, 0.05)',
                        borderColor: 'rgba(214, 51, 108, 0.2)',
                        borderWidth: '1px',
                        borderStyle: 'solid'
                    }}
                >
                    <p className="text-xs text-gray-600 text-center">
                        <span className="inline-flex items-center">
                            <svg
                                className="w-3 h-3 mr-1"
                                fill="#d6336c"
                                viewBox="0 0 20 20"
                            >
                                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                            </svg>
                            Demo: Use any email and password to try the app
                        </span>
                    </p>
                </div>
            </div>

            {/* Account Dialog */}
            <AccountDialog
                isOpen={showAccountDialog}
                onClose={() => setShowAccountDialog(false)}
            />
        </div>
    );
};

export default LoginModal; 