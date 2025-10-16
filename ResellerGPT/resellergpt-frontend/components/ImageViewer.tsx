'use client';
import React, { useEffect, useState, memo, useCallback } from 'react';
import { XMarkIcon, ChevronLeftIcon, ChevronRightIcon, MagnifyingGlassPlusIcon, MagnifyingGlassMinusIcon } from '@heroicons/react/24/outline';
import { UploadedFile } from './ChatArea/ChatMessages';

interface ImageViewerProps {
    isOpen: boolean;
    onClose: () => void;
    images: UploadedFile[];
    currentIndex: number;
    onPrevious: () => void;
    onNext: () => void;
}

type AnimationState = 'entering' | 'entered' | 'exiting';

const ImageViewer: React.FC<ImageViewerProps> = memo(({
    isOpen,
    onClose,
    images,
    currentIndex,
    onPrevious,
    onNext
}) => {
    console.log('ImageViewer render:', { isOpen, imagesLength: images.length, currentIndex });

    // Zoom state management
    const [zoom, setZoom] = useState(1);
    const [position, setPosition] = useState({ x: 0, y: 0 });
    const [isDragging, setIsDragging] = useState(false);
    const [dragStart, setDragStart] = useState({ x: 0, y: 0 });

    // Reset zoom when image changes
    useEffect(() => {
        setZoom(1);
        setPosition({ x: 0, y: 0 });
    }, [currentIndex]);

    // Reset zoom when modal opens
    useEffect(() => {
        if (isOpen) {
            setZoom(1);
            setPosition({ x: 0, y: 0 });
        }
    }, [isOpen]);

    // Handle escape key
    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            if (e.key === 'Escape') {
                onClose();
            } else if (e.key === 'ArrowLeft' && images.length > 1) {
                onPrevious();
            } else if (e.key === 'ArrowRight' && images.length > 1) {
                onNext();
            }
        };

        if (isOpen) {
            document.addEventListener('keydown', handleKeyDown);
            // Prevent body scroll when modal is open
            document.body.style.overflow = 'hidden';
        }

        return () => {
            document.removeEventListener('keydown', handleKeyDown);
            document.body.style.overflow = 'unset';
        };
    }, [isOpen, onClose, onPrevious, onNext, images.length]);

    if (!isOpen || images.length === 0) return null;

    const currentImage = images[currentIndex];

    const handleBackdropClick = (e: React.MouseEvent) => {
        if (e.target === e.currentTarget) {
            onClose();
        }
    };

    // Zoom functions
    const handleZoomIn = useCallback(() => {
        setZoom(prev => Math.min(prev * 1.5, 5)); // Max zoom 5x
    }, []);

    const handleZoomOut = useCallback(() => {
        setZoom(prev => {
            const newZoom = Math.max(prev / 1.5, 0.5); // Min zoom 0.5x
            if (newZoom <= 1) {
                setPosition({ x: 0, y: 0 }); // Reset position when zooming out to fit
            }
            return newZoom;
        });
    }, []);

    const handleResetZoom = useCallback(() => {
        setZoom(1);
        setPosition({ x: 0, y: 0 });
    }, []);

    // Mouse drag handlers for panning
    const handleMouseDown = (e: React.MouseEvent) => {
        if (zoom > 1) {
            setIsDragging(true);
            setDragStart({
                x: e.clientX - position.x,
                y: e.clientY - position.y
            });
        }
    };

    const handleMouseMove = (e: React.MouseEvent) => {
        if (isDragging && zoom > 1) {
            setPosition({
                x: e.clientX - dragStart.x,
                y: e.clientY - dragStart.y
            });
        }
    };

    const handleMouseUp = () => {
        setIsDragging(false);
    };

    // Scroll wheel zoom
    const handleWheel = (e: React.WheelEvent) => {
        e.preventDefault();
        const delta = e.deltaY;
        if (delta < 0) {
            handleZoomIn();
        } else {
            handleZoomOut();
        }
    };

    return (
        <div
            className="fixed inset-0 flex items-center justify-center z-50 animate-fadeIn backdrop-blur-sm p-2 sm:p-4 mobile-safe-area"
            onClick={handleBackdropClick}
            style={{
                zIndex: 9999,
                backgroundColor: 'rgba(255, 255, 255, 0.1)', // Very light white overlay with blur
                position: 'fixed', // Ensure fixed positioning
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
            }}
        >
            <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-6xl h-[90vh] sm:h-[85vh] mx-2 sm:mx-4 overflow-hidden animate-scaleIn flex flex-col">
                {/* Dialog Header */}
                <div className="flex items-center justify-between p-4 border-b border-gray-200 flex-shrink-0">
                    <div className="flex-1">
                        <h3 className="text-lg font-medium text-gray-900 truncate">{currentImage.name}</h3>
                        {images.length > 1 && (
                            <p className="text-sm text-gray-500 mt-1">
                                {currentIndex + 1} of {images.length}
                            </p>
                        )}
                    </div>

                    {/* Zoom Controls */}
                    <div className="flex items-center space-x-2 mr-4">
                        <div className="flex items-center bg-gray-100 rounded-lg p-1">
                            <button
                                onClick={handleZoomOut}
                                disabled={zoom <= 0.5}
                                className="p-1.5 hover:bg-gray-200 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                                title="Zoom Out"
                            >
                                <MagnifyingGlassMinusIcon className="h-4 w-4 text-gray-600" />
                            </button>
                            <span className="px-2 text-sm text-gray-600 min-w-[3rem] text-center">
                                {Math.round(zoom * 100)}%
                            </span>
                            <button
                                onClick={handleZoomIn}
                                disabled={zoom >= 5}
                                className="p-1.5 hover:bg-gray-200 rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                                title="Zoom In"
                            >
                                <MagnifyingGlassPlusIcon className="h-4 w-4 text-gray-600" />
                            </button>
                        </div>
                        <button
                            onClick={handleResetZoom}
                            className="px-3 py-1.5 text-sm bg-gray-100 hover:bg-gray-200 rounded-md transition-colors"
                            title="Reset Zoom"
                        >
                            Reset
                        </button>
                    </div>

                    <button
                        onClick={onClose}
                        className="p-2 hover:bg-gray-100 rounded-full transition-colors"
                    >
                        <XMarkIcon className="h-5 w-5 text-gray-400" />
                    </button>
                </div>

                {/* Dialog Content */}
                <div className="relative flex-1 overflow-hidden bg-gray-50">
                    {/* Image Container */}
                    <div
                        className="w-full h-full flex items-center justify-center cursor-grab active:cursor-grabbing"
                        onMouseDown={handleMouseDown}
                        onMouseMove={handleMouseMove}
                        onMouseUp={handleMouseUp}
                        onMouseLeave={handleMouseUp}
                        onWheel={handleWheel}
                        style={{ cursor: zoom > 1 ? (isDragging ? 'grabbing' : 'grab') : 'default' }}
                    >
                        <img
                            src={currentImage.preview}
                            alt={currentImage.name}
                            className="object-contain rounded-lg transition-transform duration-200 select-none"
                            style={{
                                transform: `scale(${zoom}) translate(${position.x / zoom}px, ${position.y / zoom}px)`,
                                maxWidth: '100%',
                                maxHeight: '100%',
                                pointerEvents: 'none'
                            }}
                        />
                    </div>

                    {/* Navigation buttons */}
                    {images.length > 1 && (
                        <>
                            <button
                                onClick={onPrevious}
                                className="absolute left-4 top-1/2 transform -translate-y-1/2 z-10 p-3 bg-white hover:bg-gray-100 rounded-full transition-all shadow-lg border"
                            >
                                <ChevronLeftIcon className="h-6 w-6 text-gray-600" />
                            </button>
                            <button
                                onClick={onNext}
                                className="absolute right-4 top-1/2 transform -translate-y-1/2 z-10 p-3 bg-white hover:bg-gray-100 rounded-full transition-all shadow-lg border"
                            >
                                <ChevronRightIcon className="h-6 w-6 text-gray-600" />
                            </button>
                        </>
                    )}
                </div>

                {/* Dialog Footer */}
                <div className="p-3 border-t border-gray-200 bg-gray-50 flex-shrink-0">
                    <div className="flex justify-between items-center text-sm text-gray-600">
                        <div>
                            Image viewer • {zoom > 1 ? 'Drag to pan' : 'Use zoom controls to magnify'}
                        </div>
                        <div className="flex items-center space-x-2">
                            {images.length > 1 && (
                                <span>Navigate: ← → arrows or buttons</span>
                            )}
                            <span>•</span>
                            <span>ESC to close</span>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
});

ImageViewer.displayName = 'ImageViewer';

export default ImageViewer; 