import { authAPI } from './auth';

// Helper function to detect authentication-related errors
const isAuthError = (response?: Response, error?: Error): boolean => {
    // Check for HTTP authentication errors
    if (response) {
        return response.status === 401 || response.status === 403;
    }

    // Check for network errors that might indicate session issues
    if (error) {
        const errorMessage = error.message.toLowerCase();
        return (
            errorMessage.includes('unauthorized') ||
            errorMessage.includes('forbidden') ||
            errorMessage.includes('session') ||
            errorMessage.includes('authentication') ||
            errorMessage.includes('login')
        );
    }

    return false;
};

// Helper function to dispatch authentication error events
const handleAuthenticationError = (errorInfo: string) => {
    console.log('🔒 Authentication error detected:', errorInfo);

    // Persist a message for the login modal to show after logout
    try {
        if (typeof window !== 'undefined') {
            localStorage.setItem('session_expired_message', errorInfo || 'Session expired. Please log in again.');
        }
    } catch (_) {
        // no-op
    }

    // Dispatch custom event for automatic logout
    if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('auth-error', {
            detail: {
                message: errorInfo,
                timestamp: new Date().toISOString(),
                source: 'api'
            }
        }));
    }
};

interface ChatMessage {
    role: string;
    content: string;
    timestamp: string;
}

interface UploadedImage {
    id: string;
    name: string;
    url: string;      // Backend URL instead of base64 data
    mime_type?: string;
    size?: number;
}

interface ChatRequest {
    message: string;
    user_id?: string;
    chat_history?: ChatMessage[];
    image_urls?: string[];  // Just send URLs, not full image data
}

interface ChatResponse {
    message: string;
    success: boolean;
    data?: any;
    agent_name?: string;
    timestamp?: string;
    error?: string;
}

interface StreamingChunk {
    type: string;
    content: string;
    agent_name: string;
    timestamp: string;
    suggestions?: SuggestedAction[];  // Add suggestions for button rendering
    structured_data?: StructuredData;  // Add structured data for rich UI
}

interface StructuredData {
    type: 'listing' | 'listing_edit' | 'field_update' | 'area_change' | 'available_areas' | 'status' | 'general' | 'field_validation' | 'field_suggestions' | 'bulk_update' | 'editing_templates';
    status: 'success' | 'error' | 'warning' | 'info';
    title: string;
    listing?: {
        title: string;
        brand: string;
        condition: string;
        category: string;
        size: string;
        listing_price: number;
        original_price: number;
        primary_color: string;
        secondary_color: string;
        description: string;
        platform: string;
        area: string;
        images_count: number;
    };
    area_change?: {
        from_area: string;
        to_area: string;
        platform: string;
        account_username: string;
        account_email: string;
        user_id: string;
    };
    field_change?: {
        field_name: string;
        old_value: string;
        new_value: string;
    };
    areas?: {
        platform: string;
        current_area: string;
        accounts: Array<{
            area: string;
            username: string;
            email: string;
            status: string;
        }>;
    };
    // New structured data types for enhanced editing
    validation?: {
        field_name: string;
        field_value: string;
        is_valid: boolean;
        formatted_value: string;
        suggestions: string[];
        warnings: string[];
        errors: string[];
    };
    field_suggestions?: {
        field_name: string;
        suggestions: string[];
        examples: string[];
        tips: string[];
    };
    bulk_results?: {
        successful_updates: Array<{
            field: string;
            old_value: string;
            new_value: string;
        }>;
        failed_updates: Array<{
            field: string;
            value: string;
            error: string;
        }>;
        warnings: string[];
        total_fields: number;
    };
    templates?: {
        template_type: string;
        templates: Array<{
            name: string;
            fields: Record<string, any>;
        }>;
        examples: string[];
        quick_actions: string[];
    };
}

interface SuggestedAction {
    id: string;
    label: string;           // Button text (e.g., "Publish Now")
    command: string;         // Command to send (e.g., "publish")
    description?: string;    // Optional tooltip/description
    variant?: 'primary' | 'secondary' | 'outline';  // Button styling
    icon?: string;           // Optional icon name
}

class ResellerGPTAPI {
    private baseUrl: string;

    constructor() {
        this.baseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    }

    async sendMessage(message: string, chatHistory: ChatMessage[] = []): Promise<ChatResponse> {
        try {
            const response = await fetch(`${this.baseUrl}/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                credentials: 'include', // Include session cookies
                body: JSON.stringify({
                    message,
                    user_id: authAPI.getCurrentUser()?.user_id || 'anonymous_user',
                    chat_history: chatHistory
                } as ChatRequest),
            });

            if (!response.ok) {
                // Check for authentication errors
                if (isAuthError(response)) {
                    handleAuthenticationError(`Chat request failed: ${response.status} ${response.statusText}`);
                    throw new Error('Session expired. Please log in again.');
                }
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data: ChatResponse = await response.json();
            return data;
        } catch (error) {
            console.error('Error sending message to backend:', error);

            // Check if the error might be authentication-related
            if (isAuthError(undefined, error as Error)) {
                handleAuthenticationError(`Chat request error: ${error instanceof Error ? error.message : 'Unknown error'}`);
                return {
                    message: "Session expired. Please log in again.",
                    success: false,
                    error: 'Authentication error'
                };
            }

            return {
                message: "I'm sorry, I'm having trouble connecting to the server. Please try again later.",
                success: false,
                error: error instanceof Error ? error.message : 'Unknown error'
            };
        }
    }

    async healthCheck(): Promise<boolean> {
        try {
            const response = await fetch(`${this.baseUrl}/health`);
            return response.ok;
        } catch {
            return false;
        }
    }

    // Upload images immediately when user selects them
    async uploadImages(files: File[]): Promise<{ success: boolean, images?: any[], error?: string }> {
        try {
            console.log(`📤 Uploading ${files.length} images immediately...`);

            const formData = new FormData();
            files.forEach(file => {
                formData.append('files', file);
            });

            const response = await fetch(`${this.baseUrl}/chat/upload-images`, {
                method: 'POST',
                credentials: 'include', // Include session cookies
                body: formData
            });

            if (!response.ok) {
                // Check for authentication errors
                if (isAuthError(response)) {
                    handleAuthenticationError(`Image upload failed: ${response.status} ${response.statusText}`);
                    throw new Error('Session expired. Please log in again.');
                }
                throw new Error(`Upload failed: ${response.status}`);
            }

            const result = await response.json();
            console.log(`✅ Successfully uploaded ${result.length} images`);

            return {
                success: true,
                images: result
            };

        } catch (error) {
            console.error('❌ Image upload failed:', error);

            // Check if the error might be authentication-related
            if (isAuthError(undefined, error as Error)) {
                handleAuthenticationError(`Image upload error: ${error instanceof Error ? error.message : 'Unknown error'}`);
                return {
                    success: false,
                    error: 'Session expired. Please log in again.'
                };
            }

            return {
                success: false,
                error: error instanceof Error ? error.message : 'Upload failed'
            };
        }
    }

    // Enhanced streaming method for real-time responses
    async sendStreamingMessage(
        message: string,
        chatHistory: ChatMessage[] = [],
        images: any[] = [],  // Add images parameter
        onChunk: (chunk: StreamingChunk) => void,
        onComplete: () => void,
        onError: (error: string) => void
    ): Promise<void> {
        try {
            console.log('🌊 Starting streaming request to backend...');
            console.log(`📸 Sending ${images.length} images with request`);

            const response = await fetch(`${this.baseUrl}/chat/stream`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'text/event-stream', // Important for SSE
                },
                credentials: 'include', // Include session cookies
                body: JSON.stringify({
                    message,
                    chat_history: chatHistory,
                    image_urls: images.map(img => img.url), // Send URLs
                    user_id: authAPI.getCurrentUser()?.user_id || 'anonymous_user'
                } as ChatRequest)
            });

            console.log(`📡 Response status: ${response.status}`);

            if (!response.ok) {
                // Check for authentication errors
                if (isAuthError(response)) {
                    handleAuthenticationError(`Streaming request failed: ${response.status} ${response.statusText}`);
                    throw new Error('Session expired. Please log in again.');
                }
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const reader = response.body?.getReader();
            if (!reader) {
                throw new Error('Response body is not readable');
            }

            console.log('✅ Streaming connection established');

            const decoder = new TextDecoder();
            let buffer = '';
            let eventCount = 0;

            while (true) {
                const { done, value } = await reader.read();

                if (done) {
                    console.log('🏁 Streaming completed');
                    break;
                }

                buffer += decoder.decode(value, { stream: true });

                // Process complete lines
                const lines = buffer.split('\n');
                buffer = lines.pop() || ''; // Keep incomplete line in buffer

                for (const line of lines) {
                    if (line.trim() === '') continue; // Skip empty lines

                    console.log('📥 Raw line:', line);

                    if (line.startsWith('data: ')) {
                        try {
                            const chunk = JSON.parse(line.slice(6)) as StreamingChunk; // Remove 'data: '
                            eventCount++;

                            console.log(`📦 Event ${eventCount}:`, chunk);

                            if (chunk.type === 'complete') {
                                console.log('✅ Stream completed successfully');
                                onComplete();
                                return;
                            } else if (chunk.type === 'error') {
                                console.error('❌ Stream error:', chunk.content);
                                onError(chunk.content || 'Stream error');
                                return;
                            } else {
                                // Handle all event types: ping, status, agent_start, tool, content, handoff
                                onChunk(chunk);
                            }
                        } catch (e) {
                            console.error('❌ Error parsing chunk:', e, 'Line:', line);
                        }
                    }
                }
            }

            console.log(`📊 Streaming finished with ${eventCount} events`);

        } catch (error) {
            console.error('❌ Streaming error:', error);

            // Check if the error might be authentication-related
            if (isAuthError(undefined, error as Error)) {
                handleAuthenticationError(`Streaming error: ${error instanceof Error ? error.message : 'Unknown error'}`);
                onError('Session expired. Please log in again.');
            } else {
                onError(error instanceof Error ? error.message : 'Unknown streaming error');
            }
        }
    }
}

export const api = new ResellerGPTAPI();
export type { ChatMessage, ChatResponse, StreamingChunk, SuggestedAction };

