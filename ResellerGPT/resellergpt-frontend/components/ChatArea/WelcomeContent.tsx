import React from 'react';

interface WelcomeContentProps {
    isChatStarted: boolean;
}

const WelcomeContent: React.FC<WelcomeContentProps> = ({ isChatStarted }) => {
    return (
        <div className={`text-center transition-all duration-700 ease-in-out ${isChatStarted
            ? 'opacity-0 pointer-events-none h-0 overflow-hidden'
            : 'opacity-100 pointer-events-auto'
            }`}>
            <h1 className="text-black text-4xl mb-8">What can I help with?</h1>
        </div>
    );
};

export default WelcomeContent; 