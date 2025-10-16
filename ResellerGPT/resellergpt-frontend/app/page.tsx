'use client';
import { useState, useCallback, lazy, Suspense, useEffect } from 'react';
import dynamic from 'next/dynamic';
import Sidebar from '@/components/Sidebar';
import ChatArea from '@/components/ChatArea';
import LoginModal from '@/components/LoginModal';
import { useAuth } from '@/lib/AuthContext';
import SessionExpiredDialog from '@/components/SessionExpiredDialog';

// Dynamically import performance monitor only in production
const PerformanceMonitor = dynamic(
  () => import('@/components/PerformanceMonitor'),
  { ssr: false }
);

// Lazy load ImageViewer for better performance
const ImageViewer = lazy(() => import('@/components/ImageViewer'));

// Import types
import type { UploadedFile } from '@/components/ChatArea/ChatMessages';

export default function Home() {
  const { isAuthenticated, isLoading } = useAuth();
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const [isUltraSmall, setIsUltraSmall] = useState(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState(false);

  // Collapse sidebar on logout (mobile)
  useEffect(() => {
    const onLoggedOut = () => {
      if (isMobile) {
        setIsMobileSidebarOpen(false);
      }
    };
    window.addEventListener('user-logged-out', onLoggedOut);
    return () => window.removeEventListener('user-logged-out', onLoggedOut);
  }, [isMobile]);

  // Also react to auth state change (prod builds may miss custom events)
  useEffect(() => {
    if (!isAuthenticated && isMobile) {
      setIsMobileSidebarOpen(false);
    }
  }, [isAuthenticated, isMobile]);

  // Image viewer state moved to root level
  const [imageViewerOpen, setImageViewerOpen] = useState(false);
  const [viewerImages, setViewerImages] = useState<UploadedFile[]>([]);
  const [currentImageIndex, setCurrentImageIndex] = useState(0);

  // Detect mobile screen size
  useEffect(() => {
    const checkMobile = () => {
      const mobile = window.innerWidth < 768; // md breakpoint
      const ultraSmall = window.innerWidth < 400; // ultra-small screens
      setIsMobile(mobile);
      // Auto-collapse sidebar on mobile
      if (mobile) {
        setIsSidebarCollapsed(true);
        setIsMobileSidebarOpen(false);
      }
      // Add ultra-small class to body for CSS targeting
      if (ultraSmall) {
        document.body.classList.add('ultra-small-screen');
      } else {
        document.body.classList.remove('ultra-small-screen');
      }
    };

    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  const toggleSidebar = () => {
    if (isMobile) {
      setIsMobileSidebarOpen(!isMobileSidebarOpen);
    } else {
      setIsSidebarCollapsed(!isSidebarCollapsed);
    }
  };

  const closeMobileSidebar = () => {
    if (isMobile) {
      setIsMobileSidebarOpen(false);
    }
  };

  // Image viewer handlers
  const handleImageView = useCallback((images: UploadedFile[], index: number) => {
    console.log('Opening image viewer:', { images, index });
    setViewerImages(images);
    setCurrentImageIndex(index);
    setImageViewerOpen(true);
  }, []);

  const closeImageViewer = useCallback(() => {
    setImageViewerOpen(false);
  }, []);

  const goToPrevious = useCallback(() => {
    setCurrentImageIndex(prev => (prev > 0 ? prev - 1 : viewerImages.length - 1));
  }, [viewerImages.length]);

  const goToNext = useCallback(() => {
    setCurrentImageIndex(prev => (prev < viewerImages.length - 1 ? prev + 1 : 0));
  }, [viewerImages.length]);

  // Show loading spinner while checking authentication
  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  // Main app layout element (memoized) to avoid remounting ChatArea
  const appLayout = (
    <div className="flex h-screen font-roboto text-black overflow-hidden">
      <PerformanceMonitor />

      {/* Mobile Sidebar Overlay */}
      {isMobile && isMobileSidebarOpen && (
        <div
          className="fixed inset-0 bg-black bg-opacity-40 backdrop-blur-custom z-40 md:hidden mobile-sidebar-overlay"
          onClick={closeMobileSidebar}
        />
      )}

      {/* Sidebar */}
      <div className={`
        ${isMobile
          ? `fixed inset-y-0 left-0 z-50 transform transition-transform duration-300 ease-in-out ${isMobileSidebarOpen ? 'translate-x-0' : '-translate-x-full'
          }`
          : 'relative'
        }
      `}>
        <Sidebar
          isCollapsed={isMobile ? false : isSidebarCollapsed}
          onToggle={toggleSidebar}
          isMobile={isMobile}
          onMobileClose={closeMobileSidebar}
        />
      </div>

      {/* Main Content Area */}
      <div className={`
        flex-1 flex flex-col
        ${!isMobile && !isSidebarCollapsed ? 'ml-0' : ''}
        transition-all duration-300 ease-in-out
      `}>
        <ChatArea
          isSidebarCollapsed={isMobile ? true : isSidebarCollapsed}
          onImageView={handleImageView}
          onToggleSidebar={toggleSidebar}
          isMobile={isMobile}
          onLogout={() => {
            window.dispatchEvent(new CustomEvent('user-logged-out'));
          }}
        />
      </div>

      {/* Image Viewer Modal - Rendered at root level for proper viewport positioning */}
      {imageViewerOpen && (
        <Suspense fallback={
          <div className="fixed inset-0 bg-black bg-opacity-20 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-4 shadow-lg mx-4">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-gray-900 mx-auto"></div>
              <p className="text-sm text-gray-600 mt-2">Loading viewer...</p>
            </div>
          </div>
        }>
          <ImageViewer
            isOpen={imageViewerOpen}
            onClose={closeImageViewer}
            images={viewerImages}
            currentIndex={currentImageIndex}
            onPrevious={goToPrevious}
            onNext={goToNext}
          />
        </Suspense>
      )}

      {/* Session Expired Dialog */}
      <SessionExpiredDialog />
    </div>
  );

  // Show login modal if not authenticated
  if (!isAuthenticated) {
    return (
      <>
        {/* Actual Frontend Interface (will be blurred by modal overlay) */}
        {appLayout}
        {/* Login Modal */}
        <LoginModal isOpen={true} />
      </>
    );
  }

  // Show main app if authenticated
  return appLayout;
}
