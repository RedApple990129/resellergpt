import React, { useEffect, useRef, memo, useCallback, useState } from 'react';
import { ClipboardDocumentIcon, PencilIcon, HandThumbUpIcon, HandThumbDownIcon, ArrowPathIcon, EyeIcon, CheckIcon, XMarkIcon } from '@heroicons/react/24/outline';
import TextareaAutosize from 'react-textarea-autosize';
import TypingIndicator from './TypingIndicator';
import { SuggestedAction } from '@/lib/api';
import MessageParser from './MessageParser';

export interface UploadedFile {
    id: string;
    file: File;
    preview: string;  // Local preview for UI
    name: string;
    url?: string;     // Backend URL after upload
    uploaded?: boolean;  // Upload status
    uploading?: boolean; // Currently uploading
    error?: string;   // Upload error if any
}

export interface Message {
    id: string;
    text: string;
    sender: 'user' | 'ai';
    timestamp: Date;
    files?: UploadedFile[];
    suggestions?: SuggestedAction[];
    structured_data?: any;  // Add structured data support
}

interface ChatMessagesProps {
    isChatStarted: boolean;
    messages: Message[];
    onImageView: (images: UploadedFile[], index: number) => void;
    isAiTyping: boolean;
    onRegenerate?: (messageId: string) => void;
    onEdit?: (messageId: string, newText: string) => void;
    onSuggestionClick?: (command: string) => void;
}

const ChatMessages: React.FC<ChatMessagesProps> = memo(({ isChatStarted, messages, onImageView, isAiTyping, onRegenerate, onEdit, onSuggestionClick }) => {
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const [copiedMessageId, setCopiedMessageId] = useState<string | null>(null);
    const [editingMessageId, setEditingMessageId] = useState<string | null>(null);
    const [editingText, setEditingText] = useState<string>('');

    // Suggestion buttons component
    const SuggestionButtons: React.FC<{ suggestions: SuggestedAction[] }> = ({ suggestions }) => {
        if (!suggestions || suggestions.length === 0) return null;

        const getButtonStyle = (variant: string = 'secondary') => {
            // Exact same style as SuggestionButtons.tsx for complete consistency
            const baseStyle = 'border-gray-300 text-gray-600 hover:bg-gray-100 hover:text-gray-800 transition-colors';

            switch (variant) {
                case 'primary':
                    return `${baseStyle} text-blue-600 hover:text-blue-700`;
                case 'outline':
                    return `${baseStyle} text-blue-600 hover:text-blue-700`;
                default:
                    return baseStyle; // Pure SuggestionButtons.tsx style
            }
        };

        return (
            <div className="mt-4 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2 max-w-4xl">
                {suggestions.map((suggestion) => (
                    <button
                        key={suggestion.id}
                        onClick={() => onSuggestionClick?.(suggestion.command)}
                        className={`px-3 py-2 text-sm font-medium rounded-full border border-solid w-full ${getButtonStyle(suggestion.variant)}`}
                        title={suggestion.label}
                    >
                        {suggestion.command}
                    </button>
                ))}
            </div>
        );
    };

    // Auto-scroll to bottom when new messages are added or typing indicator changes
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages, isAiTyping]);

    // Enhanced copy handler with feedback and error handling
    const handleCopyMessage = useCallback(async (text: string, messageId: string) => {
        try {
            // Try modern clipboard API first
            if (navigator.clipboard && window.isSecureContext) {
                await navigator.clipboard.writeText(text);
            } else {
                // Fallback for older browsers or non-secure contexts
                const textArea = document.createElement('textarea');
                textArea.value = text;
                textArea.style.position = 'fixed';
                textArea.style.left = '-999999px';
                textArea.style.top = '-999999px';
                document.body.appendChild(textArea);
                textArea.focus();
                textArea.select();
                document.execCommand('copy');
                textArea.remove();
            }

            // Show success feedback
            setCopiedMessageId(messageId);
            setTimeout(() => setCopiedMessageId(null), 2000); // Hide after 2 seconds

            console.log('✅ Message copied to clipboard');
        } catch (err) {
            console.error('❌ Failed to copy message:', err);
            // Could show an error toast here in the future
        }
    }, []);

    const handleEditMessage = useCallback((messageId: string) => {
        const message = messages.find(msg => msg.id === messageId);
        if (message && message.sender === 'user') {
            setEditingMessageId(messageId);
            setEditingText(message.text);
        }
    }, [messages]);

    const handleSaveEdit = useCallback(() => {
        if (editingMessageId && editingText.trim() && onEdit) {
            onEdit(editingMessageId, editingText.trim());
            setEditingMessageId(null);
            setEditingText('');
        }
    }, [editingMessageId, editingText, onEdit]);

    const handleCancelEdit = useCallback(() => {
        setEditingMessageId(null);
        setEditingText('');
    }, []);

    const handleThumbUp = useCallback((messageId: string) => {
        console.log('Thumb up:', messageId);
    }, []);

    const handleThumbDown = useCallback((messageId: string) => {
        console.log('Thumb down:', messageId);
    }, []);

    const handleRegenerate = useCallback((messageId: string) => {
        onRegenerate?.(messageId);
    }, [onRegenerate]);

    if (!isChatStarted) return null;

    return (
        <div className="h-full p-4 overflow-y-auto custom-scrollbar">
            <div className={`space-y-4 pb-4 mx-auto px-4 sm:px-6 lg:px-8 ${isChatStarted
                ? 'w-full max-w-3xl'
                : 'w-full max-w-2xl'
                }`}>
                {messages.length === 0 ? (
                    <div className="text-center text-gray-500 mt-8">
                        <p>Start a conversation...</p>
                    </div>
                ) : (
                    messages.filter((message) => {
                        // Filter out AI messages that contain unwanted content but no structured data
                        if (message.sender === 'ai' && !message.structured_data) {
                            const text = message.text?.toLowerCase() || '';
                            // Filter out welcome/edit mode messages that don't have structured data
                            if (text.includes('welcome to the editing phase') ||
                                text.includes('ready to edit your draft') ||
                                text.includes('here\'s what you currently have') ||
                                text.includes('what would you like to edit')) {
                                return false;
                            }
                        }
                        return true;
                    }).map((message) => (
                        <div key={message.id} className={`flex ${message.sender === 'user' && editingMessageId === message.id ? 'justify-start' : (message.sender === 'user' ? 'justify-end' : 'justify-start')}`}>
                            {message.sender === 'user' ? (
                                // User message - right aligned when not editing, full width when editing
                                <div className={`w-full flex ${editingMessageId === message.id ? '' : 'justify-end'}`}>
                                    <div className={`group flex flex-col ${editingMessageId === message.id ? 'w-full items-stretch' : 'items-end'}`}>
                                        {editingMessageId === message.id ? (
                                            // Edit mode - full width
                                            <div className="w-full">
                                                <div className="bg-gray-200 text-black px-4 py-3 rounded-[20px] w-full">
                                                    {/* Images */}
                                                    {message.files && message.files.length > 0 && (
                                                        <div className="mb-2 flex flex-wrap gap-2 justify-end">
                                                            {message.files.map((file, index) => (
                                                                <div
                                                                    key={file.id}
                                                                    className="relative individual-image-hover cursor-pointer"
                                                                    onClick={() => onImageView(message.files!, index)}
                                                                >
                                                                    <img
                                                                        src={file.preview}
                                                                        alt={file.name}
                                                                        className="w-20 h-20 object-cover rounded-lg border border-gray-300 transition-all duration-200"
                                                                    />
                                                                    {/* Hover overlay */}
                                                                    <div className="absolute inset-0 bg-grey bg-opacity-10 opacity-0 transition-opacity duration-200 flex items-center justify-center rounded-lg pointer-events-none eye-overlay">
                                                                        <EyeIcon className="h-6 w-6 text-white drop-shadow-lg" />
                                                                    </div>
                                                                </div>
                                                            ))}
                                                        </div>
                                                    )}
                                                    {/* Edit form - full width */}
                                                    <div className="space-y-2">
                                                        <TextareaAutosize
                                                            value={editingText}
                                                            onChange={(e) => setEditingText(e.target.value)}
                                                            className="w-full bg-transparent border-0 rounded px-0 py-0 text-sm resize-none focus:outline-none focus:ring-0"
                                                            minRows={1}
                                                            maxRows={5}
                                                            autoFocus
                                                        />
                                                        <div className="flex justify-end space-x-2">
                                                            <button
                                                                onClick={handleCancelEdit}
                                                                className="px-2 py-1 text-xs bg-gray-200 hover:bg-gray-300 rounded transition-colors"
                                                            >
                                                                Cancel
                                                            </button>
                                                            <button
                                                                onClick={handleSaveEdit}
                                                                className="px-2 py-1 text-xs bg-gray-200 hover:bg-gray-300 text-gray-800 rounded transition-colors"
                                                                disabled={!editingText.trim()}
                                                            >
                                                                Save
                                                            </button>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                        ) : (
                                            // Display mode - constrained width
                                            <div className="bg-gray-200 text-black px-4 py-1 rounded-[20px] max-w-xs md:max-w-sm min-w-0">
                                                {/* Images */}
                                                {message.files && message.files.length > 0 && (
                                                    <div className="mb-2 flex flex-wrap gap-2 justify-end">
                                                        {message.files.map((file, index) => (
                                                            <div
                                                                key={file.id}
                                                                className="relative individual-image-hover cursor-pointer"
                                                                onClick={() => onImageView(message.files!, index)}
                                                            >
                                                                <img
                                                                    src={file.preview}
                                                                    alt={file.name}
                                                                    className="w-20 h-20 object-cover rounded-lg border border-gray-300 transition-all duration-200"
                                                                />
                                                                {/* Hover overlay */}
                                                                <div className="absolute inset-0 bg-grey bg-opacity-10 opacity-0 transition-opacity duration-200 flex items-center justify-center rounded-lg pointer-events-none eye-overlay">
                                                                    <EyeIcon className="h-6 w-6 text-white drop-shadow-lg" />
                                                                </div>
                                                            </div>
                                                        ))}
                                                    </div>
                                                )}
                                                {/* Enhanced Message Display */}
                                                {message.text && (
                                                    <div className="text-sm leading-relaxed whitespace-pre-wrap">
                                                        {message.text}
                                                    </div>
                                                )}
                                            </div>
                                        )}
                                        {/* Action Icons - Hide when editing */}
                                        {editingMessageId !== message.id && (
                                            <div className="flex items-center space-x-2 mt-1 mr-2 opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                                                <button
                                                    className="p-1.5 hover:bg-gray-200 rounded-full transition-colors relative"
                                                    onClick={() => handleCopyMessage(message.text, message.id)}
                                                    title="Copy message"
                                                >
                                                    {copiedMessageId === message.id ? (
                                                        <CheckIcon className="h-4 w-4 text-green-600" />
                                                    ) : (
                                                        <ClipboardDocumentIcon className="h-4 w-4 text-gray-500" />
                                                    )}
                                                    {copiedMessageId === message.id && (
                                                        <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-1 px-2 py-1 bg-gray-800 text-white text-xs rounded whitespace-nowrap">
                                                            Copied!
                                                        </div>
                                                    )}
                                                </button>
                                                <button
                                                    className="p-1.5 hover:bg-gray-200 rounded-full transition-colors"
                                                    onClick={() => handleEditMessage(message.id)}
                                                    title="Edit message"
                                                >
                                                    <PencilIcon className="h-4 w-4 text-gray-500 stroke-width" />
                                                </button>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            ) : (
                                // AI message - full width within container
                                <div className="w-full">
                                    <div className="group flex flex-col items-start">
                                        <div className="text-gray-800 p-3 rounded-lg w-full">
                                            <div className="flex items-start space-x-3">
                                                <div className="text-sm leading-relaxed min-w-0 flex-1">
                                                    <MessageParser
                                                        content={message.text || ''}
                                                        structured_data={message.structured_data}
                                                    />
                                                </div>
                                            </div>
                                            {/* Suggestion Buttons - Only show for the latest AI message */}
                                            {message.suggestions && message.suggestions.length > 0 && (() => {
                                                // Find the last AI message
                                                const lastAiMessageIndex = messages.map((m, i) => ({ msg: m, index: i }))
                                                    .filter(({ msg }) => msg.sender === 'ai')
                                                    .pop()?.index;
                                                return messages.indexOf(message) === lastAiMessageIndex;
                                            })() && (
                                                    <SuggestionButtons suggestions={message.suggestions} />
                                                )}
                                        </div>
                                        {/* Action Icons */}
                                        <div className="flex items-center space-x-2 mt-1 ml-2 opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                                            <button
                                                className="p-1.5 hover:bg-gray-200 rounded-full transition-colors relative"
                                                onClick={() => handleCopyMessage(message.text, message.id)}
                                                title="Copy message"
                                            >
                                                {copiedMessageId === message.id ? (
                                                    <CheckIcon className="h-4 w-4 text-green-600" />
                                                ) : (
                                                    <ClipboardDocumentIcon className="h-4 w-4 text-gray-500" />
                                                )}
                                                {copiedMessageId === message.id && (
                                                    <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-1 px-2 py-1 bg-gray-800 text-white text-xs rounded whitespace-nowrap">
                                                        Copied!
                                                    </div>
                                                )}
                                            </button>
                                            <button
                                                className="p-1.5 hover:bg-gray-200 rounded-full transition-colors"
                                                onClick={() => handleThumbUp(message.id)}
                                                title="Good response"
                                            >
                                                <HandThumbUpIcon className="h-4 w-4 text-gray-500" />
                                            </button>
                                            <button
                                                className="p-1.5 hover:bg-gray-200 rounded-full transition-colors"
                                                onClick={() => handleThumbDown(message.id)}
                                                title="Poor response"
                                            >
                                                <HandThumbDownIcon className="h-4 w-4 text-gray-500" />
                                            </button>
                                            <button
                                                className="p-1.5 hover:bg-gray-200 rounded-full transition-colors"
                                                onClick={() => handleRegenerate(message.id)}
                                                title="Regenerate response"
                                            >
                                                <ArrowPathIcon className="h-4 w-4 text-gray-500" />
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    ))
                )}

                {/* Typing indicator */}
                {isAiTyping && <TypingIndicator />}

                {/* Auto-scroll target */}
                <div ref={messagesEndRef} />
            </div>
        </div>
    );
});

ChatMessages.displayName = 'ChatMessages';

export default ChatMessages; 