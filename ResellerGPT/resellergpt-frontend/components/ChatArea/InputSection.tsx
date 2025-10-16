'use client';
import React, { useRef, useCallback, memo, useState } from 'react';
import TextareaAutosize from 'react-textarea-autosize';
import { PaperClipIcon, MicrophoneIcon, SpeakerWaveIcon, XMarkIcon, EyeIcon, PaperAirplaneIcon, PauseIcon } from '@heroicons/react/24/outline';
import { UploadedFile } from './ChatMessages';

interface InputSectionProps {
    message: string;
    setMessage: (message: string) => void;
    isChatStarted: boolean;
    onSendMessage: () => void;
    uploadedFiles: UploadedFile[];
    setUploadedFiles: (files: UploadedFile[]) => void;
    onImageView: (images: UploadedFile[], index: number) => void;
    isAiTyping: boolean;
}

const InputSection: React.FC<InputSectionProps> = memo(({
    message,
    setMessage,
    isChatStarted,
    onSendMessage,
    uploadedFiles,
    setUploadedFiles,
    onImageView,
    isAiTyping
}) => {
    const textareaRef = useRef<HTMLTextAreaElement>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    const handleKeyDown = useCallback((e: React.KeyboardEvent<HTMLTextAreaElement>) => {
        if (e.key === 'Enter') {
            // If Shift+Enter or Ctrl+Enter, allow new line
            if (e.shiftKey || e.ctrlKey) {
                return; // Let the default behavior happen (new line)
            }

            // If just Enter, prevent new line and send message (unless AI is typing)
            e.preventDefault();
            if (!isAiTyping && (message.trim() || uploadedFiles.length > 0)) {
                onSendMessage();
            }
        }
    }, [onSendMessage, isAiTyping, message, uploadedFiles]);

    const handleSendPauseClick = useCallback(() => {
        if (isAiTyping) {
            // TODO: Implement pause/stop functionality
            console.log('Pause/Stop clicked - functionality to be implemented');
        } else if (message.trim() || uploadedFiles.length > 0) {
            onSendMessage();
        }
    }, [isAiTyping, message, uploadedFiles, onSendMessage]);

    const handleFileSelect = useCallback(() => {
        fileInputRef.current?.click();
    }, []);

    const handleFileChange = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
        const files = Array.from(e.target.files || []);
        const imageFiles = files.filter(file => file.type.startsWith('image/'));

        if (imageFiles.length === 0) return;

        // Create preview files first (for immediate UI feedback)
        const previewFiles: UploadedFile[] = imageFiles.map(file => ({
            id: Date.now().toString() + Math.random().toString(36).substr(2, 9),
            file,
            preview: URL.createObjectURL(file),
            name: file.name,
            uploading: true
        }));

        // Add preview files to UI immediately
        const newUploadedFiles = [...uploadedFiles, ...previewFiles];
        setUploadedFiles(newUploadedFiles);

        // Upload images immediately to backend
        const { api } = await import('@/lib/api');
        const uploadResult = await api.uploadImages(imageFiles);

        if (uploadResult.success && uploadResult.images) {
            // Update files with uploaded URLs - use the current state including new preview files
            const updatedFiles = newUploadedFiles.map((file: UploadedFile) => {
                const uploadedImage = uploadResult.images?.find(img => img.name === file.name);
                if (uploadedImage && file.uploading) {
                    return {
                        ...file,
                        url: uploadedImage.url,
                        uploaded: true,
                        uploading: false
                    };
                }
                return file;
            });
            setUploadedFiles(updatedFiles);

            console.log(`✅ Successfully uploaded ${uploadResult.images.length} images`);
        } else {
            // Mark failed uploads - use the current state including new preview files
            const failedFiles = newUploadedFiles.map((file: UploadedFile) => {
                if (file.uploading) {
                    return {
                        ...file,
                        uploading: false,
                        error: uploadResult.error || 'Upload failed'
                    };
                }
                return file;
            });
            setUploadedFiles(failedFiles);

            console.error('❌ Upload failed:', uploadResult.error);
        }

        // Reset input
        if (fileInputRef.current) {
            fileInputRef.current.value = '';
        }
    }, [setUploadedFiles, uploadedFiles]);

    const removeFile = useCallback((fileId: string) => {
        setUploadedFiles(uploadedFiles.filter(file => file.id !== fileId));
    }, [uploadedFiles, setUploadedFiles]);

    // Determine if send button should be enabled
    const canSend = !isAiTyping && (message.trim() || uploadedFiles.length > 0);

    return (
        <div className={`transition-all duration-700 ease-out mx-auto px-4 sm:px-6 lg:px-8 ${isChatStarted
            ? 'w-full max-w-3xl p-4'
            : 'w-full max-w-2xl'
            }`}>
            <div className="bg-gray-50 rounded-3xl flex flex-col p-4 shadow-lg">
                {/* Hidden file input */}
                <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    multiple
                    onChange={handleFileChange}
                    className="hidden"
                />

                {/* Image preview area */}
                {uploadedFiles.length > 0 && (
                    <div className="mb-3 p-2 border-b border-gray-200">
                        <div className="flex flex-wrap gap-2">
                            {uploadedFiles.map((file) => (
                                <div key={file.id} className="relative group">
                                    <img
                                        src={file.preview}
                                        alt={file.name}
                                        className={`w-16 h-16 object-cover rounded-lg border-2 cursor-pointer transition-all duration-200 ${file.uploaded
                                            ? 'border-green-500 opacity-100'
                                            : file.uploading
                                                ? 'border-blue-500 opacity-75'
                                                : file.error
                                                    ? 'border-red-500 opacity-50'
                                                    : 'border-gray-300'
                                            } hover:border-blue-400`}
                                        onClick={() => onImageView(uploadedFiles, uploadedFiles.indexOf(file))}
                                    />

                                    {/* Upload status indicator */}
                                    {file.uploading && (
                                        <div className="absolute inset-0 flex items-center justify-center bg-black bg-opacity-50 rounded-lg">
                                            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                                        </div>
                                    )}

                                    {file.uploaded && (
                                        <div className="absolute -top-1 -right-1 w-5 h-5 bg-green-500 rounded-full flex items-center justify-center">
                                            <svg className="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                                            </svg>
                                        </div>
                                    )}

                                    {file.error && (
                                        <div className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 rounded-full flex items-center justify-center">
                                            <svg className="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                                            </svg>
                                        </div>
                                    )}

                                    <button
                                        onClick={() => removeFile(file.id)}
                                        className="absolute -top-2 -right-2 w-6 h-6 bg-red-500 hover:bg-red-600 text-white rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity duration-200"
                                        aria-label="Remove image"
                                    >
                                        <XMarkIcon className="h-4 w-4" />
                                    </button>

                                    {/* Error tooltip */}
                                    {file.error && (
                                        <div className="absolute bottom-full left-1/2 transform -translate-x-1/2 mb-2 px-2 py-1 bg-red-600 text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity duration-200 whitespace-nowrap">
                                            {file.error}
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                <TextareaAutosize
                    ref={textareaRef}
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    placeholder={isAiTyping ? "ResellerGPT is thinking..." : "Ask me anything"}
                    className={`bg-transparent border-0 outline-0 ml-2 mt-1 resize-none custom-scrollbar autosize-scrollbar ${isAiTyping ? 'text-gray-400 cursor-not-allowed' : 'text-gray-800'
                        }`}
                    minRows={1}
                    maxRows={uploadedFiles.length > 0 ? 2 : 3}
                    onKeyDown={handleKeyDown}
                    disabled={isAiTyping}
                />
                <div className="flex justify-between items-center mt-2.5">
                    <div className="flex">
                        <div
                            className={`mr-2.5 p-2 rounded-full transition-colors group relative ${isAiTyping
                                ? 'cursor-not-allowed opacity-50'
                                : 'hover:bg-gray-200 cursor-pointer'
                                }`}
                            onClick={isAiTyping ? undefined : handleFileSelect}
                        >
                            <PaperClipIcon className="h-5 w-5 text-gray-600" />
                            <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-2 px-2 py-1 bg-gray-800 text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
                                Attach file
                            </div>
                        </div>
                    </div>

                    {/* Send/Pause Button */}
                    <div className="flex">
                        <button
                            onClick={handleSendPauseClick}
                            className={`p-2 rounded-full transition-colors group relative ${isAiTyping
                                ? 'bg-gray-200 hover:bg-grey-300 cursor-pointer'
                                : canSend
                                    ? 'hover:bg-gray-200 cursor-pointer'
                                    : 'bg-gray-300 cursor-not-allowed opacity-50'
                                }`}
                            disabled={!isAiTyping && !canSend}
                        >
                            {isAiTyping ? (
                                <PauseIcon className="h-5 w-5 text-gray-600" />
                            ) : (
                                <PaperAirplaneIcon className="h-5 w-5 text-gray-600" />
                            )}
                            <div className="absolute top-full left-1/2 transform -translate-x-1/2 mt-2 px-2 py-1 bg-gray-800 text-white text-xs rounded opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
                                {isAiTyping ? 'Pause' : 'Send'}
                            </div>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
});

InputSection.displayName = 'InputSection';

export default InputSection; 