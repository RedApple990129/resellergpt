import React from 'react';
import SidebarHeader from './SidebarHeader';
import SidebarNavigation from './SidebarNavigation';
import SidebarHistory from './SidebarHistory';
import SidebarFooter from './SidebarFooter';

interface SidebarProps {
    isCollapsed: boolean;
    onToggle: () => void;
    isMobile?: boolean;
    onMobileClose?: () => void;
}

const Sidebar: React.FC<SidebarProps> = ({
    isCollapsed,
    onToggle,
    isMobile = false,
    onMobileClose
}) => {
    return (
        <div className={`
            h-screen bg-gray-50 flex flex-col justify-between transition-all duration-300 ease-in-out overflow-hidden
            ${isMobile
                ? 'w-[85vw] max-w-64 min-w-[200px] shadow-xl mobile-sidebar'
                : isCollapsed
                    ? 'w-16'
                    : 'w-64 max-w-[280px]'
            }
        `}>
            {/* Top Section */}
            <div className="flex flex-col">
                <SidebarHeader
                    isCollapsed={isCollapsed}
                    onToggle={onToggle}
                    isMobile={isMobile}
                    onMobileClose={onMobileClose}
                />
                <SidebarNavigation isCollapsed={isCollapsed} isMobile={isMobile} onMobileClose={onMobileClose} />
                <SidebarHistory isCollapsed={isCollapsed} isMobile={isMobile} onMobileClose={onMobileClose} />
            </div>

            {/* Bottom Section */}
            <SidebarFooter isCollapsed={isCollapsed} />
        </div>
    );
};

export default Sidebar; 