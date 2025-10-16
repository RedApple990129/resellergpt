'use client';
import React from 'react';

interface AccountDialogProps {
    isOpen: boolean;
    onClose: () => void;
}

const AccountDialog: React.FC<AccountDialogProps> = ({ isOpen, onClose }) => {
    if (!isOpen) return null;

    const signupUrl = "https://app.crosslisting.com/auth/signup-options";

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 mobile-safe-area">
            {/* Background Overlay */}
            <div
                className="absolute inset-0"
                style={{
                    backdropFilter: 'blur(8px)',
                    WebkitBackdropFilter: 'blur(8px)',
                    backgroundColor: 'rgba(0, 0, 0, 0.4)',
                }}
                onClick={onClose}
            />

            {/* Dialog Content */}
            <div
                className="relative bg-white rounded-lg shadow-xl w-full max-w-md mx-auto p-4 sm:p-6 md:p-8 font-roboto border border-red-200/50 max-h-[90vh] overflow-y-auto"
                style={{
                    boxShadow: `0 25px 50px -12px rgba(239, 68, 68, 0.3), 0 0 0 1px rgba(239, 68, 68, 0.1)`
                }}
            >
                {/* Header */}
                <div className="text-center mb-6">
                    <div className="w-16 h-16 mx-auto mb-4 flex items-center justify-center bg-red-100 rounded-full">
                        <svg className="w-8 h-8 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z" />
                        </svg>
                    </div>
                    <h2 className="text-2xl font-bold text-gray-900 mb-2">
                        Authentication Failed
                    </h2>
                </div>

                {/* Message */}
                <div className="mb-6 text-center">
                    <p className="text-gray-700 leading-relaxed mb-4">
                        Please check your username and password.<br /> They must be the same as your
                        <strong className="text-pink-600"> SideKick account</strong>.
                    </p>
                    <p className="text-gray-700 leading-relaxed">
                        If you don't have an account on SideKick, please create one by visiting:
                    </p>
                </div>

                {/* Link */}
                <div className="mb-6 text-center">
                    <a
                        href={signupUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center px-4 py-2 bg-pink-600 text-white font-medium rounded-lg hover:bg-pink-700 transition-colors duration-200"
                    >
                        <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                        </svg>
                        Create SideKick Account
                    </a>
                </div>

                {/* URL Display */}
                <div className="mb-6">
                    <div className="bg-gray-50 p-3 rounded-lg border border-gray-200">
                        <p className="text-sm text-gray-600 font-mono break-all">
                            {signupUrl}
                        </p>
                    </div>
                </div>

                {/* Close Button */}
                <div className="flex justify-center">
                    <button
                        onClick={onClose}
                        className="px-6 py-2 bg-gray-200 text-gray-800 font-medium rounded-lg hover:bg-gray-300 transition-colors duration-200"
                    >
                        Close
                    </button>
                </div>
            </div>
        </div>
    );
};

export default AccountDialog; 