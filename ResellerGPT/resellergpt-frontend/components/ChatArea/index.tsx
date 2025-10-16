'use client';
import React, { useState, useCallback, lazy, Suspense, useEffect, useRef } from 'react';
import Header from './Header';
import WelcomeContent from './WelcomeContent';
import InputSection from './InputSection';
import SuggestionButtons from './SuggestionButtons';
import ChatMessages, { Message, UploadedFile } from './ChatMessages';
import Footer from './Footer';
import TypingIndicator from './TypingIndicator';
import ProfileAvatar from '@/components/ProfileAvatar';
import { api, ChatMessage, StreamingChunk, SuggestedAction } from '@/lib/api';
import { useAuth } from '@/lib/AuthContext';
import { authAPI } from '@/lib/auth';

interface ChatAreaProps {
    isSidebarCollapsed: boolean;
    onImageView: (images: UploadedFile[], index: number) => void;
    onToggleSidebar?: () => void;
    isMobile?: boolean;
    onLogout: () => void;
}

const ChatArea: React.FC<ChatAreaProps> = ({
    isSidebarCollapsed,
    onImageView,
    onToggleSidebar,
    isMobile = false,
    onLogout
}) => {
    const { isAuthenticated } = useAuth();
    const [message, setMessage] = useState('');
    const [isChatStarted, setIsChatStarted] = useState(false);
    const [messages, setMessages] = useState<Message[]>([]);
    const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
    const [isAiTyping, setIsAiTyping] = useState(false);
    const abortControllerRef = useRef<AbortController | null>(null);

    // Clear chat state on logout or when starting a new chat (custom event)
    useEffect(() => {
        const clearChat = () => {
            if (abortControllerRef.current) {
                abortControllerRef.current.abort();
                abortControllerRef.current = null;
            }
            setMessages([]);
            setIsChatStarted(false);
            setMessage('');
            setUploadedFiles([]);
            setIsAiTyping(false);
        };

        window.addEventListener('user-logged-out', clearChat as EventListener);
        window.addEventListener('new-chat', clearChat as EventListener);
        return () => {
            window.removeEventListener('user-logged-out', clearChat as EventListener);
            window.removeEventListener('new-chat', clearChat as EventListener);
        };
    }, []);

    // Also clear chat reactively when auth state becomes unauthenticated (reliable in prod builds)
    useEffect(() => {
        if (!isAuthenticated) {
            if (abortControllerRef.current) {
                abortControllerRef.current.abort();
                abortControllerRef.current = null;
            }
            setMessages([]);
            setIsChatStarted(false);
            setMessage('');
            setUploadedFiles([]);
            setIsAiTyping(false);
        }
    }, [isAuthenticated]);

    const handleStopGeneration = useCallback(() => {
        if (abortControllerRef.current) {
            console.log('🛑 Stopping AI generation...');
            abortControllerRef.current.abort();
            abortControllerRef.current = null;
            setIsAiTyping(false);
        }
    }, []);

    const handleSendMessage = useCallback(async () => {
        // Pre-check session before attempting streaming
        if (!authAPI.isAuthenticated() || !(await authAPI.checkSession())) {
            // Persist a friendly message and dispatch auth-error to trigger modal
            try {
                localStorage.setItem('session_expired_message', 'Your session has expired. Please sign in again.');
            } catch { }
            if (typeof window !== 'undefined') {
                window.dispatchEvent(new CustomEvent('auth-error', { detail: { source: 'precheck' } }));
            }
            return;
        }

        if (message || uploadedFiles.length > 0) {
            // Create user message with exact input (no trimming) and files
            const userMessage: Message = {
                id: Date.now().toString(),
                text: message,
                sender: 'user',
                timestamp: new Date(),
                files: uploadedFiles.length > 0 ? uploadedFiles : undefined
            };

            // Clear suggestions from all previous messages and add user message to chat
            setMessages(prev => [
                ...prev.map(msg => ({ ...msg, suggestions: undefined })), // Clear all previous suggestions
                userMessage
            ]);

            // Start chat mode - this will trigger the UI transformation
            setIsChatStarted(true);

            // Clear the textarea and uploaded files after sending
            const currentMessage = message;
            setMessage('');
            setUploadedFiles([]);

            // Show typing indicator
            setIsAiTyping(true);

            // Convert current messages to ChatMessage format for API
            const chatHistory: ChatMessage[] = messages.map(msg => ({
                role: msg.sender === 'user' ? 'user' : 'assistant',
                content: msg.text,
                timestamp: msg.timestamp.toISOString()
            }));

            try {
                console.log('🚀 Starting chat request...');

                // Always use streaming for better user experience
                let streamingContent = '';
                let statusContent = '';
                let currentStreamingMessage: Message | null = null;
                let currentAgent = 'listing_agent';
                let currentSuggestions: SuggestedAction[] = [];

                await api.sendStreamingMessage(
                    currentMessage,
                    chatHistory,
                    uploadedFiles.filter(file => file.uploaded && file.url), // Only send successfully uploaded images
                    (chunk: StreamingChunk) => {
                        console.log('📦 Received chunk:', chunk);

                        // Handle different event types from backend
                        if (chunk.type === 'ping') {
                            // Connection established - just log it
                            console.log('🔗 Connection established');
                            return;
                        }

                        if (chunk.type === 'status') {
                            // Initial processing status
                            statusContent = `${chunk.content}\n\n`;
                            streamingContent = statusContent;
                        } else if (chunk.type === 'agent_start') {
                            // Agent processing starts
                            currentAgent = chunk.agent_name;
                            statusContent += `${chunk.content}\n\n`;
                            streamingContent = statusContent;
                        } else if (chunk.type === 'tool') {
                            // Tool execution
                            statusContent += `${chunk.content}\n`;
                            streamingContent = statusContent;
                        } else if (chunk.type === 'handoff') {
                            // Agent handoff
                            currentAgent = chunk.agent_name;
                            statusContent += `\n${chunk.content}\n\n`;
                            streamingContent = statusContent;
                        } else if (chunk.type === 'content') {
                            // Main agent response content - accumulate instead of overwrite
                            // Remove status content and keep only the actual content chunks
                            if (streamingContent === statusContent) {
                                // First content chunk - replace status with actual content
                                streamingContent = chunk.content;
                            } else {
                                // Subsequent content chunks - append with spacing
                                streamingContent += `\n\n${chunk.content}`;
                            }
                        } else if (chunk.type === 'suggestions') {
                            // Final suggestions chunk with clean content and parsed suggestions
                            console.log('🎯 Received suggestions chunk from backend:', chunk.suggestions);
                            console.log('🎯 Received structured data from backend:', chunk.structured_data);
                            console.log('🎯 Structured data type:', chunk.structured_data?.type);
                            console.log('🎯 Structured data title:', chunk.structured_data?.title);
                            console.log('🎯 Clean content length:', chunk.content?.length || 0);
                            streamingContent = chunk.content; // Use clean content without suggestion sections
                            currentSuggestions = chunk.suggestions || [];

                            // Force update with clean content, suggestions, and structured data
                            if (currentStreamingMessage) {
                                setMessages(prev => prev.map(msg =>
                                    msg.id === currentStreamingMessage!.id
                                        ? {
                                            ...msg,
                                            text: streamingContent,
                                            suggestions: currentSuggestions,
                                            structured_data: chunk.structured_data
                                        }
                                        : msg
                                ));
                            }
                        } else if (chunk.type === 'error') {
                            // Error occurred
                            streamingContent = statusContent + `\n\n❌ **Error:** ${chunk.content}`;
                        }

                        if (!currentStreamingMessage) {
                            // Create initial streaming message
                            currentStreamingMessage = {
                                id: (Date.now() + 1).toString(),
                                text: streamingContent,
                                sender: 'ai',
                                timestamp: new Date(),
                                suggestions: currentSuggestions,
                                structured_data: chunk.structured_data
                            };
                            setMessages(prev => [...prev, currentStreamingMessage!]);
                        } else {
                            // Update existing streaming message (only update if not already handled in suggestions)
                            if (chunk.type !== 'suggestions') {
                                setMessages(prev => prev.map(msg =>
                                    msg.id === currentStreamingMessage!.id
                                        ? {
                                            ...msg,
                                            text: streamingContent,
                                            suggestions: currentSuggestions,
                                            structured_data: chunk.structured_data || msg.structured_data
                                        }
                                        : msg
                                ));
                            }
                        }
                    },
                    () => {
                        // Streaming completed
                        console.log('✅ Streaming completed successfully');
                        setIsAiTyping(false);
                    },
                    (error: string) => {
                        // Streaming error
                        console.error('❌ Streaming failed:', error);
                        setIsAiTyping(false);

                        const errorMessage: Message = {
                            id: (Date.now() + 2).toString(),
                            text: `❌ **Error:** ${error}\n\nPlease try again or contact support if the problem persists.`,
                            sender: 'ai',
                            timestamp: new Date()
                        };

                        setMessages(prev => [...prev, errorMessage]);
                    }
                );

            } catch (error) {
                console.error('❌ Chat request failed:', error);
                setIsAiTyping(false);

                // Fallback to regular chat if streaming fails
                try {
                    console.log('🔄 Falling back to regular chat...');
                    const response = await api.sendMessage(currentMessage, chatHistory);

                    const aiMessage: Message = {
                        id: (Date.now() + 1).toString(),
                        text: response.message,
                        sender: 'ai',
                        timestamp: new Date()
                    };

                    setMessages(prev => [...prev, aiMessage]);
                } catch (fallbackError) {
                    console.error('❌ Fallback also failed:', fallbackError);

                    const errorMessage: Message = {
                        id: (Date.now() + 1).toString(),
                        text: "I'm sorry, I'm having trouble connecting to the server. Please try again later.",
                        sender: 'ai',
                        timestamp: new Date()
                    };

                    setMessages(prev => [...prev, errorMessage]);
                }
            }
        }
    }, [message, uploadedFiles, messages]);

    const handleSuggestionClick = useCallback((command: string) => {
        console.log('🎯 Suggestion clicked:', command);

        // Prevent sending if AI is already typing
        if (isAiTyping) {
            console.log('⏳ AI is typing, suggestion click ignored');
            return;
        }

        // Set the message and trigger send
        setMessage(command);

        // Use a more reliable approach - trigger the existing send logic
        setTimeout(() => {
            if (!isAiTyping) { // Double-check AI isn't typing
                handleSendMessage();
            }
        }, 50); // Shorter delay
    }, [isAiTyping, handleSendMessage, setMessage]);

    const handleRegenerate = useCallback(async (messageId: string) => {
        // Find the message to regenerate
        const messageIndex = messages.findIndex(msg => msg.id === messageId);
        if (messageIndex === -1 || messages[messageIndex].sender !== 'ai') {
            console.log('❌ Cannot regenerate: message not found or not an AI message');
            return;
        }

        // Find the corresponding user message (should be the previous message)
        let userMessageIndex = messageIndex - 1;
        while (userMessageIndex >= 0 && messages[userMessageIndex].sender !== 'user') {
            userMessageIndex--;
        }

        if (userMessageIndex < 0) {
            console.log('❌ Cannot regenerate: no corresponding user message found');
            return;
        }

        const userMessage = messages[userMessageIndex];
        console.log('🔄 Regenerating response for message:', userMessage.text);

        // Remove the AI message and all subsequent messages
        const updatedMessages = messages.slice(0, messageIndex);
        setMessages(updatedMessages);

        // Show typing indicator
        setIsAiTyping(true);

        // Convert messages up to the user message to ChatMessage format for API
        const chatHistory: ChatMessage[] = updatedMessages.map(msg => ({
            role: msg.sender === 'user' ? 'user' : 'assistant',
            content: msg.text,
            timestamp: msg.timestamp.toISOString()
        }));

        try {
            console.log('🚀 Starting regeneration request...');

            // Use streaming for the regenerated response
            let streamingContent = '';
            let statusContent = '';
            let currentStreamingMessage: Message | null = null;

            await api.sendStreamingMessage(
                userMessage.text,
                chatHistory,
                userMessage.files?.filter(file => file.uploaded && file.url) || [], // Include uploaded files from original message
                (chunk: StreamingChunk) => {
                    console.log('📦 Received regeneration chunk:', chunk);

                    // Handle different event types from backend
                    if (chunk.type === 'ping') {
                        console.log('🔗 Regeneration connection established');
                        return;
                    }

                    if (chunk.type === 'status') {
                        statusContent = `${chunk.content}\n\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'agent_start') {
                        statusContent += `${chunk.content}\n\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'tool') {
                        statusContent += `${chunk.content}\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'handoff') {
                        statusContent += `\n${chunk.content}\n\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'content') {
                        streamingContent = statusContent + chunk.content;
                    } else if (chunk.type === 'error') {
                        streamingContent = statusContent + `\n\n❌ **Error:** ${chunk.content}`;
                    }

                    if (!currentStreamingMessage) {
                        // Create initial streaming message
                        currentStreamingMessage = {
                            id: (Date.now() + 1).toString(),
                            text: streamingContent,
                            sender: 'ai',
                            timestamp: new Date()
                        };
                        setMessages(prev => [...prev, currentStreamingMessage!]);
                    } else {
                        // Update existing streaming message
                        setMessages(prev => prev.map(msg =>
                            msg.id === currentStreamingMessage!.id
                                ? { ...msg, text: streamingContent }
                                : msg
                        ));
                    }
                },
                () => {
                    // Regeneration completed
                    console.log('✅ Regeneration completed successfully');
                    setIsAiTyping(false);
                },
                (error: string) => {
                    // Regeneration error
                    console.error('❌ Regeneration failed:', error);
                    setIsAiTyping(false);

                    const errorMessage: Message = {
                        id: (Date.now() + 2).toString(),
                        text: `❌ **Regeneration Error:** ${error}\n\nPlease try again or contact support if the problem persists.`,
                        sender: 'ai',
                        timestamp: new Date()
                    };

                    setMessages(prev => [...prev, errorMessage]);
                }
            );

        } catch (error) {
            console.error('❌ Regeneration request failed:', error);
            setIsAiTyping(false);

            const errorMessage: Message = {
                id: (Date.now() + 1).toString(),
                text: "I'm sorry, I'm having trouble regenerating the response. Please try again later.",
                sender: 'ai',
                timestamp: new Date()
            };

            setMessages(prev => [...prev, errorMessage]);
        }
    }, [messages]);

    const handleEdit = useCallback(async (messageId: string, newText: string) => {
        // Find the message to edit
        const messageIndex = messages.findIndex(msg => msg.id === messageId);
        if (messageIndex === -1 || messages[messageIndex].sender !== 'user') {
            console.log('❌ Cannot edit: message not found or not a user message');
            return;
        }

        const originalMessage = messages[messageIndex];
        console.log('✏️ Editing message:', originalMessage.text, '→', newText);

        // Update the user message with new text
        const updatedMessage = { ...originalMessage, text: newText };

        // Remove all messages after the edited user message (including AI responses)
        const updatedMessages = messages.slice(0, messageIndex + 1).map(msg =>
            msg.id === messageId ? updatedMessage : msg
        );

        setMessages(updatedMessages);

        // Show typing indicator for new AI response
        setIsAiTyping(true);

        // Convert messages up to the edited message to ChatMessage format for API
        const chatHistory: ChatMessage[] = updatedMessages.slice(0, -1).map(msg => ({
            role: msg.sender === 'user' ? 'user' : 'assistant',
            content: msg.text,
            timestamp: msg.timestamp.toISOString()
        }));

        try {
            console.log('🚀 Starting request for edited message...');

            // Use streaming for the response to edited message
            let streamingContent = '';
            let statusContent = '';
            let currentStreamingMessage: Message | null = null;

            await api.sendStreamingMessage(
                newText,
                chatHistory,
                originalMessage.files?.filter(file => file.uploaded && file.url) || [], // Include original uploaded files
                (chunk: StreamingChunk) => {
                    console.log('📦 Received edit response chunk:', chunk);

                    // Handle different event types from backend
                    if (chunk.type === 'ping') {
                        console.log('🔗 Edit response connection established');
                        return;
                    }

                    if (chunk.type === 'status') {
                        statusContent = `${chunk.content}\n\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'agent_start') {
                        statusContent += `${chunk.content}\n\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'tool') {
                        statusContent += `${chunk.content}\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'handoff') {
                        statusContent += `\n${chunk.content}\n\n`;
                        streamingContent = statusContent;
                    } else if (chunk.type === 'content') {
                        streamingContent = statusContent + chunk.content;
                    } else if (chunk.type === 'error') {
                        streamingContent = statusContent + `\n\n❌ **Error:** ${chunk.content}`;
                    }

                    if (!currentStreamingMessage) {
                        // Create initial streaming message
                        currentStreamingMessage = {
                            id: (Date.now() + 1).toString(),
                            text: streamingContent,
                            sender: 'ai',
                            timestamp: new Date()
                        };
                        setMessages(prev => [...prev, currentStreamingMessage!]);
                    } else {
                        // Update existing streaming message
                        setMessages(prev => prev.map(msg =>
                            msg.id === currentStreamingMessage!.id
                                ? { ...msg, text: streamingContent }
                                : msg
                        ));
                    }
                },
                () => {
                    // Edit response completed
                    console.log('✅ Edit response completed successfully');
                    setIsAiTyping(false);
                },
                (error: string) => {
                    // Edit response error
                    console.error('❌ Edit response failed:', error);
                    setIsAiTyping(false);

                    const errorMessage: Message = {
                        id: (Date.now() + 2).toString(),
                        text: `❌ **Edit Response Error:** ${error}\n\nPlease try again or contact support if the problem persists.`,
                        sender: 'ai',
                        timestamp: new Date()
                    };

                    setMessages(prev => [...prev, errorMessage]);
                }
            );

        } catch (error) {
            console.error('❌ Edit response request failed:', error);
            setIsAiTyping(false);

            const errorMessage: Message = {
                id: (Date.now() + 1).toString(),
                text: "I'm sorry, I'm having trouble generating a response to your edited message. Please try again later.",
                sender: 'ai',
                timestamp: new Date()
            };

            setMessages(prev => [...prev, errorMessage]);
        }
    }, [messages]);

    return (
        <div className={`h-screen bg-white flex flex-col w-full ${isMobile ? 'mobile-content-padding' : ''}`}>
            {/* Mobile Header with Hamburger Menu */}
            {isMobile && (
                <div className="flex items-center justify-between p-4 bg-white border-b border-gray-200 md:hidden mobile-header">
                    <button
                        onClick={onToggleSidebar}
                        className="p-2 hover:bg-gray-100 rounded-lg transition-colors mobile-button"
                        aria-label="Toggle menu"
                    >
                        <svg className="w-6 h-6 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                        </svg>
                    </button>
                    <h1 className="text-lg font-semibold text-gray-800">ResellerGPT</h1>
                    <ProfileAvatar onLogout={onLogout} />
                </div>
            )}

            {/* Desktop Header */}
            {/* {!isMobile && <Header />} */}

            {/* Main Content Area */}
            <div className={`flex-1 flex flex-col min-h-0 ${isMobile ? 'mobile-content-padding' : ''}`}>
                {isChatStarted ? (
                    <>
                        {/* Chat Messages Area - Takes remaining height */}
                        <div className="flex-1 min-h-0">
                            <ChatMessages
                                isChatStarted={isChatStarted}
                                messages={messages}
                                onImageView={onImageView}
                                isAiTyping={isAiTyping}
                                onRegenerate={handleRegenerate}
                                onEdit={handleEdit}
                                onSuggestionClick={handleSuggestionClick}
                            />
                        </div>

                        {/* Input Section - Fixed height at bottom on desktop, hidden on mobile */}
                        {!isMobile && (
                            <div className="flex-shrink-0">
                                <InputSection
                                    message={message}
                                    setMessage={setMessage}
                                    isChatStarted={isChatStarted}
                                    onSendMessage={handleSendMessage}
                                    uploadedFiles={uploadedFiles}
                                    setUploadedFiles={setUploadedFiles}
                                    onImageView={onImageView}
                                    isAiTyping={isAiTyping}
                                />
                            </div>)}
                    </>
                ) : (
                    /* Welcome State - Centered content */
                    <div className="flex-1 flex flex-col justify-center">
                        {/* Welcome Content */}
                        <WelcomeContent isChatStarted={isChatStarted} />

                        {/* Input Section - Only show on desktop in welcome state */}
                        {!isMobile && (
                            <InputSection
                                message={message}
                                setMessage={setMessage}
                                isChatStarted={isChatStarted}
                                onSendMessage={handleSendMessage}
                                uploadedFiles={uploadedFiles}
                                setUploadedFiles={setUploadedFiles}
                                onImageView={onImageView}
                                isAiTyping={isAiTyping}
                            />
                        )}

                        {/* Suggestion Buttons */}
                        {/* <SuggestionButtons isChatStarted={isChatStarted} /> */}
                    </div>
                )}
            </div>

            {/* Mobile Input Section - Fixed at bottom of viewport */}
            {isMobile && (
                <div className="fixed bottom-0 left-0 right-0 z-30 bg-white px-4 pt-3 pb-4 mobile-safe-area mobile-input-fixed">
                    <InputSection
                        message={message}
                        setMessage={setMessage}
                        isChatStarted={isChatStarted}
                        onSendMessage={handleSendMessage}
                        uploadedFiles={uploadedFiles}
                        setUploadedFiles={setUploadedFiles}
                        onImageView={onImageView}
                        isAiTyping={isAiTyping}
                    />
                </div>
            )}

            {/* Footer - Hidden on mobile to avoid interfering with fixed input */}
            {!isMobile && <Footer />}
        </div>
    );
};

export default ChatArea;

// Add mobile input section before the last closing div
// This is handled in the component return statement 