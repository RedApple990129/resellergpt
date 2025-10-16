import React from 'react';

const TypingIndicator: React.FC = () => {
    return (
        <div className="flex justify-start mb-4">
            <div className="bg-gray-100 text-black px-4 py-3 rounded-[20px] max-w-sm">
                <div className="flex items-center space-x-1">
                    <div className="flex space-x-1">
                        <div className="w-2 h-2 bg-gray-400 rounded-full typing-dot"></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full typing-dot"></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full typing-dot"></div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default TypingIndicator; 