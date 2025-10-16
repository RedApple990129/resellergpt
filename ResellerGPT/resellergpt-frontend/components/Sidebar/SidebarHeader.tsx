import React from 'react';
import Image from 'next/image';
import { Bars3CenterLeftIcon } from "@heroicons/react/24/outline";

interface SidebarHeaderProps {
    isCollapsed: boolean;
    onToggle: () => void;
    isMobile?: boolean;
    onMobileClose?: () => void;
}

const SidebarHeader: React.FC<SidebarHeaderProps> = ({
    isCollapsed,
    onToggle,
    isMobile = false,
    onMobileClose
}) => {
    return (
        <>
            {isCollapsed ? (
                <div className="p-2.5">
                    {/* Logo Item - matches navigation item styling */}
                    <div className="flex items-center rounded-lg justify-center p-2">
                        <Image src="/favicon.ico" alt="logo" width={20} height={20} className="mx-0 my-2"></Image>
                    </div>

                    {/* Hamburger Item - matches navigation item styling */}
                    <div
                        className="flex items-center rounded-lg hover:bg-gray-200 transition-colors justify-center p-2 cursor-pointer mt-1"
                        onClick={onToggle}
                    >
                        <Bars3CenterLeftIcon className="h-5 w-5 text-gray-500 mx-0 my-2" />
                    </div>
                </div>
            ) : (
                <div className="flex justify-between px-5 pt-5 mb-2">
                    <div className="flex items-center">
                        <Image src="/favicon.ico" alt="logo" width={20} height={20}></Image>
                        <p className="text-lg font-bold ml-2">ResellerGPT</p>
                    </div>
                    <div
                        className="cursor-pointer hover:bg-gray-200 p-1 rounded transition-colors mt-1"
                        onClick={onToggle}
                    >
                        <Bars3CenterLeftIcon className="h-5 w-5 text-gray-500" />
                    </div>
                </div>
            )}
        </>
    );
};

export default SidebarHeader; 