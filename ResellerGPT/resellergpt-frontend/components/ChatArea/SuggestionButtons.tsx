import React from 'react';
import { PhotoIcon, MagnifyingGlassIcon, Square3Stack3DIcon } from '@heroicons/react/24/outline';

interface SuggestionButtonsProps {
    isChatStarted: boolean;
}

const SuggestionButtons: React.FC<SuggestionButtonsProps> = ({ isChatStarted }) => {
    return (
        <div className={`text-center transition-all duration-700 ease-in-out ${isChatStarted
            ? 'opacity-0 pointer-events-none h-0 overflow-hidden'
            : 'opacity-100 pointer-events-auto'
            }`}>
            <div className="flex justify-center items-center mt-4">
                <div className="flex justify-center items-center m-1 rounded-full border border-solid border-gray-300 px-2.5 text-gray-600 text-sm hover:bg-gray-100 hover:text-gray-800 transition-colors cursor-pointer">
                    <PhotoIcon className="h-5 w-5 text-green-500 m-2" />
                    <p className='mr-2'>Photo Editing</p>
                </div>

                <div className="flex justify-center items-center m-1 rounded-full border border-solid border-gray-300 px-2.5 text-gray-600 text-sm hover:bg-gray-100 hover:text-gray-800 transition-colors cursor-pointer">
                    <MagnifyingGlassIcon className="h-5 w-5 text-orange-500 m-2" />
                    <p className='mr-2'>Product Research</p>
                </div>

                <div className="flex justify-center items-center m-1 rounded-full border border-solid border-gray-300 px-2.5 text-gray-600 text-sm hover:bg-gray-100 hover:text-gray-800 transition-colors cursor-pointer">
                    <Square3Stack3DIcon className="h-5 w-5 text-blue-500 m-2" />
                    <p className='mr-2'>Update Pricing</p>
                </div>

                <div className="flex justify-center items-center m-1 rounded-full border border-solid border-gray-300 text-gray-600 text-sm hover:bg-gray-100 hover:text-gray-800 transition-colors cursor-pointer">
                    <p className='my-2 mx-4'>More</p>
                </div>
            </div>
        </div>
    );
};

export default SuggestionButtons; 