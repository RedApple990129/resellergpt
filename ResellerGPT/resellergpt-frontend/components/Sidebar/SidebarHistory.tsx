import React from 'react';

interface SidebarHistoryProps {
    isCollapsed: boolean;
    isMobile?: boolean;
    onMobileClose?: () => void;
}

const SidebarHistory: React.FC<SidebarHistoryProps> = ({ isCollapsed, isMobile = false, onMobileClose }) => {
    return (
        <div className={`transition-opacity duration-300 ${isCollapsed ? 'opacity-0 h-0 overflow-hidden' : 'opacity-100'
            }`}>
            <div className="px-2.5">
                {/**
                <p className="text-xs font-thin pl-2.5 mt-4 mb-2 text-gray-600">
                    <strong>Chats</strong>
                </p>
                <div className="rounded-lg pl-2.5 hover:bg-gray-200 transition-colors cursor-pointer" onClick={() => { if (isMobile) onMobileClose?.(); }}>
                    <p className="text-sm py-2 text-gray-800">New Chat</p>
                </div>
                */}
            </div>
        </div>
    );
};

export default SidebarHistory; 