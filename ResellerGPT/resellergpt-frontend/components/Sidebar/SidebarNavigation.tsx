import React from 'react';
import { PencilSquareIcon, MagnifyingGlassIcon, DocumentTextIcon } from "@heroicons/react/24/outline";

interface SidebarNavigationProps {
    isCollapsed: boolean;
    isMobile?: boolean;
    onMobileClose?: () => void;
}

const SidebarNavigation: React.FC<SidebarNavigationProps> = ({ isCollapsed, isMobile = false, onMobileClose }) => {
    return (
        <div className="p-2.5">
            {/* New Chat Item */}
            <div className={`flex items-center rounded-lg hover:bg-gray-200 transition-colors cursor-pointer ${isCollapsed ? 'justify-center p-2' : 'pl-2.5'
                }`} onClick={() => {
                    if (typeof window !== 'undefined') {
                        try {
                            window.dispatchEvent(new CustomEvent('new-chat'));
                        } catch (_) {
                            // no-op
                        }
                    }
                    if (isMobile) onMobileClose?.();
                }}>
                <PencilSquareIcon className={`h-5 w-5 text-gray-500 ${isCollapsed ? 'mx-0 my-2' : 'mx-5 my-2'
                    }`} />
                <div className={`text-sm transition-opacity duration-300 ${isCollapsed ? 'opacity-0 w-0 overflow-hidden' : 'opacity-100'
                    }`}>
                    <p className="text-black-400 m-0">New Chat</p>
                </div>
            </div>

            {/* Explore Agent Item - temporarily hidden */}
            {/**
            <div className={`flex items-center rounded-lg hover:bg-gray-200 transition-colors mt-1 cursor-pointer ${isCollapsed ? 'justify-center p-2' : 'pl-2.5'
                }`} onClick={() => { if (isMobile) onMobileClose?.(); }}>
                <MagnifyingGlassIcon className={`h-5 w-5 text-gray-500 ${isCollapsed ? 'mx-0 my-2' : 'mx-5 my-2'
                    }`} />
                <div className={`text-sm transition-opacity duration-300 ${isCollapsed ? 'opacity-0 w-0 overflow-hidden' : 'opacity-100'
                    }`}>
                    <p className="text-black-400">Explore Agent</p>
                </div>
            </div>
            */}

            {/* Histories Item - temporarily hidden */}
            {/**
            <div className={`flex items-center rounded-lg hover:bg-gray-200 transition-colors mt-1 cursor-pointer ${isCollapsed ? 'justify-center p-2' : 'pl-2.5'
                }`} onClick={() => { if (isMobile) onMobileClose?.(); }}>
                <DocumentTextIcon className={`h-5 w-5 text-gray-500 ${isCollapsed ? 'mx-0 my-2' : 'mx-5 my-2'
                    }`} />
                <div className={`text-sm transition-opacity duration-300 ${isCollapsed ? 'opacity-0 w-0 overflow-hidden' : 'opacity-100'
                    }`}>
                    <p className="text-black-400">Histories</p>
                </div>
            </div>
            */}
        </div>
    );
};

export default SidebarNavigation; 