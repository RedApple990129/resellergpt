'use client';
import React, { useEffect, useState } from 'react';

const SessionExpiredDialog: React.FC = () => {
    const [isOpen, setIsOpen] = useState(false);
    const [message, setMessage] = useState<string>('Your session has expired. Please sign in again.');

    useEffect(() => {
        const handleAuthError = (event: Event) => {
            let msg = 'Your session has expired. Please sign in again.';
            try {
                const custom = event as CustomEvent;
                if (custom?.detail?.message) {
                    msg = custom.detail.message;
                } else {
                    const persisted = localStorage.getItem('session_expired_message');
                    if (persisted) msg = persisted;
                }
            } catch { }
            setMessage(msg);
            setIsOpen(true);
        };

        window.addEventListener('auth-error', handleAuthError);
        return () => window.removeEventListener('auth-error', handleAuthError);
    }, []);

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-60 flex items-center justify-center p-4">
            {/* Dim background */}
            <div className="absolute inset-0 bg-black/30" />

            {/* Dialog */}
            <div className="relative bg-white rounded-lg shadow-xl w-full max-w-sm mx-auto p-5 border border-gray-200">
                <div className="flex items-start">
                    <div className="flex-shrink-0 mr-3">
                        <div className="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center">
                            <svg className="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M12 18.5a6.5 6.5 0 100-13 6.5 6.5 0 000 13z" />
                            </svg>
                        </div>
                    </div>
                    <div className="flex-1">
                        <h3 className="text-sm font-semibold text-gray-800 mb-1">Session expired</h3>
                        <p className="text-sm text-gray-600">{message}</p>
                    </div>
                </div>
                <div className="mt-5 flex justify-end gap-2">
                    <button
                        onClick={() => setIsOpen(false)}
                        className="px-3 py-1.5 rounded-md text-sm bg-gray-200 hover:bg-gray-300 text-gray-700"
                    >
                        OK
                    </button>
                </div>
            </div>
        </div>
    );
};

export default SessionExpiredDialog; 