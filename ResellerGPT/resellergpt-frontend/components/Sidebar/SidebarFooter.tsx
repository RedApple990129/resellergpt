import React, { useState, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { UserCircleIcon, GiftIcon, ArrowRightStartOnRectangleIcon } from "@heroicons/react/24/outline";
import { useAuth } from '@/lib/AuthContext';

interface SidebarFooterProps {
    isCollapsed: boolean;
}

const SidebarFooter: React.FC<SidebarFooterProps> = ({ isCollapsed }) => {
    const { user, logout } = useAuth();
    const [showLogoutMenu, setShowLogoutMenu] = useState(false);
    const menuRef = useRef<HTMLDivElement>(null);
    const profileRef = useRef<HTMLDivElement>(null);
    const [menuPosition, setMenuPosition] = useState({ top: 0, left: 0, width: 0 });

    // Calculate menu position when it opens
    useEffect(() => {
        if (showLogoutMenu && profileRef.current) {
            const rect = profileRef.current.getBoundingClientRect();
            const viewportHeight = window.innerHeight;
            const viewportWidth = window.innerWidth;

            // Calculate position to the right of the profile
            let top = rect.top;
            let left = rect.right + 8; // 8px to the right of profile
            const menuWidth = 200; // Estimated menu width
            const menuHeight = 50; // Estimated menu height

            // Adjust if menu would overflow viewport width
            if (left + menuWidth > viewportWidth) {
                left = rect.left - menuWidth - 8; // Show to the left instead
            }

            // Adjust if menu would overflow viewport height
            if (top + menuHeight > viewportHeight) {
                top = viewportHeight - menuHeight - 8; // Move up to fit
            }

            // Ensure menu doesn't go above viewport
            if (top < 8) {
                top = 8;
            }

            setMenuPosition({
                top: top,
                left: left,
                width: menuWidth
            });
        }
    }, [showLogoutMenu]);

    // Close menu when clicking outside
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (menuRef.current && !menuRef.current.contains(event.target as Node) &&
                profileRef.current && !profileRef.current.contains(event.target as Node)) {
                setShowLogoutMenu(false);
            }
        };

        if (showLogoutMenu) {
            document.addEventListener('mousedown', handleClickOutside);
        }

        return () => {
            document.removeEventListener('mousedown', handleClickOutside);
        };
    }, [showLogoutMenu]);

    const handleProfileClick = () => {
        // Allow toggle regardless of collapsed state
        setShowLogoutMenu(!showLogoutMenu);
    };

    // Render logout menu via portal to escape overflow constraints
    const LogoutMenu = () => {
        if (!showLogoutMenu) return null;

        const menuContent = (
            <div
                ref={menuRef}
                className="fixed bg-white border border-gray-200 rounded-lg shadow-xl py-1 z-[60] min-w-[180px]"
                style={{
                    top: `${menuPosition.top}px`,
                    left: `${menuPosition.left}px`,
                    width: `${menuPosition.width}px`
                }}
            >
                {/* Visual connection arrow - only show when menu is to the right */}
                {profileRef.current && menuPosition.left > profileRef.current.getBoundingClientRect().right && (
                    <div
                        className="absolute left-0 top-1/2 transform -translate-y-1/2 -translate-x-full"
                        style={{
                            width: 0,
                            height: 0,
                            borderTop: '6px solid transparent',
                            borderBottom: '6px solid transparent',
                            borderRight: '6px solid #e5e7eb'
                        }}
                    />
                )}

                <button
                    onClick={async (e) => {
                        e.stopPropagation();
                        await logout();
                        setShowLogoutMenu(false);
                    }}
                    className="w-full text-left px-4 py-3 text-sm text-gray-700 hover:bg-gray-100 flex items-center transition-colors rounded-lg"
                >
                    <ArrowRightStartOnRectangleIcon className="h-4 w-4 mr-3 flex-shrink-0 text-gray-500" />
                    <span className="truncate font-medium">Sign out</span>
                </button>
            </div>
        );

        // Render via portal to escape sidebar overflow
        if (typeof window !== 'undefined') {
            return createPortal(menuContent, document.body);
        }
        return null;
    };

    return (
        <div className="w-full sidebar-content">
            {/* Profile Section */}
            <div className="p-2.5 border-t border-gray-200 mb-5 relative w-full">
                <div
                    ref={profileRef}
                    className={`flex items-center rounded-lg hover:bg-gray-200 transition-colors cursor-pointer w-full ${isCollapsed ? 'justify-center p-1' : 'pl-2.5 py-2'
                        }`}
                    onClick={handleProfileClick}
                >
                    <div className={`flex-shrink-0 ${isCollapsed ? '' : 'mr-3'}`}>
                        <UserCircleIcon className="h-5 w-5 text-gray-500" />
                    </div>
                    {!isCollapsed && (
                        <div className="flex-1 text-sm min-w-0 pr-2 sidebar-user-info">
                            <p className="text-gray-800 leading-tight truncate font-medium">
                                {user?.name || 'User'}
                            </p>
                            <p className="text-xs text-gray-500 mt-0.5 truncate">
                                {user?.email || 'user@example.com'}
                            </p>
                        </div>
                    )}
                    {!isCollapsed && (
                        <div className="flex-shrink-0">
                            <ArrowRightStartOnRectangleIcon className="h-4 w-4 text-gray-400" />
                        </div>
                    )}
                </div>
            </div>

            {/* Logout Menu rendered via portal */}
            <LogoutMenu />
        </div>
    );
};

export default SidebarFooter; 