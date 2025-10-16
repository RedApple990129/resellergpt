'use client';
import { useEffect } from 'react';

interface LayoutShift extends PerformanceEntry {
    value: number;
    hadRecentInput: boolean;
    sources: any[];
}

// Performance monitoring component
const PerformanceMonitor = () => {
    useEffect(() => {
        // Only run in production
        if (process.env.NODE_ENV !== 'production') return;

        // Web Vitals monitoring
        const reportWebVitals = (metric: any) => {
            console.log(`${metric.name}: ${metric.value}`);

            // You can send this data to analytics service
            // Example: analytics.track(metric.name, metric.value);
        };

        // Core Web Vitals
        const measureCLS = () => {
            let clsValue = 0;
            let clsEntries: any[] = [];

            const observer = new PerformanceObserver((entryList) => {
                for (const entry of entryList.getEntries() as LayoutShift[]) {
                    if (!entry.hadRecentInput) {
                        const firstSessionEntry = clsEntries[0];
                        const lastSessionEntry = clsEntries[clsEntries.length - 1];

                        if (!firstSessionEntry ||
                            entry.startTime - lastSessionEntry.startTime < 1000 ||
                            entry.startTime - firstSessionEntry.startTime < 5000) {
                            clsEntries.push(entry);
                            clsValue += (entry as any).value;
                        } else {
                            clsEntries = [entry];
                            clsValue = (entry as any).value;
                        }
                    }
                }

                reportWebVitals({
                    name: 'CLS',
                    value: clsValue
                });
            });

            observer.observe({ entryTypes: ['layout-shift'] });
        };

        const measureLCP = () => {
            const observer = new PerformanceObserver((entryList) => {
                const entries = entryList.getEntries();
                const lastEntry = entries[entries.length - 1];

                reportWebVitals({
                    name: 'LCP',
                    value: lastEntry.startTime
                });
            });

            observer.observe({ entryTypes: ['largest-contentful-paint'] });
        };

        const measureFID = () => {
            const observer = new PerformanceObserver((entryList) => {
                for (const entry of entryList.getEntries()) {
                    reportWebVitals({
                        name: 'FID',
                        value: (entry as any).processingStart - entry.startTime
                    });
                }
            });

            observer.observe({ entryTypes: ['first-input'] });
        };

        // Initialize monitoring
        try {
            measureCLS();
            measureLCP();
            measureFID();
        } catch (error) {
            console.log('Performance monitoring not supported');
        }

        // Memory usage monitoring (if available)
        const monitorMemory = () => {
            if ('memory' in performance) {
                const memory = (performance as any).memory;
                reportWebVitals({
                    name: 'Memory Usage',
                    value: memory.usedJSHeapSize / memory.totalJSHeapSize
                });
            }
        };

        // Monitor memory every 30 seconds
        const memoryInterval = setInterval(monitorMemory, 30000);

        return () => {
            clearInterval(memoryInterval);
        };
    }, []);

    return null; // This component doesn't render anything
};

export default PerformanceMonitor; 