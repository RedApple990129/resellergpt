import React from 'react';
import {
    DocumentTextIcon,
    TagIcon,
    CurrencyDollarIcon,
    CheckCircleIcon,
    BuildingStorefrontIcon,
    MapPinIcon,
    UserIcon,
    ArrowRightIcon,
    ExclamationTriangleIcon,
    InformationCircleIcon,
    SparklesIcon,
    PhotoIcon,
    ClockIcon,
    XCircleIcon,
    Cog6ToothIcon,
    GlobeAltIcon,
    SwatchIcon,
    TruckIcon,
    // New icons for enhanced editing features
    ShieldCheckIcon,
    LightBulbIcon,
    QueueListIcon,
    DocumentDuplicateIcon,
    ExclamationCircleIcon
} from '@heroicons/react/24/outline';

interface ParsedMessage {
    type: 'status' | 'listing' | 'area' | 'general';
    title?: string;
    status?: 'success' | 'error' | 'warning' | 'info';
    data?: Record<string, any>;
    sections?: Array<{
        title: string;
        items: Array<{ key: string; value: string; icon?: any }>;
    }>;
    content?: string;
    lists?: Array<{
        type: 'bullet' | 'numbered';
        items: string[];
    }>;
}

interface MessageParserProps {
    content: string;
    structured_data?: any;  // Add structured data support
}

// Helper function to escape regex special characters
const escapeRegex = (str: string): string => {
    return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
};

// Parse the entire message and extract structured data
const parseMessage = (content: string): ParsedMessage => {
    const result: ParsedMessage = {
        type: 'general',
        sections: [],
        lists: []
    };

    // Detect message type and status
    const lowerContent = content.toLowerCase();

    // Status detection
    if (content.includes('✅') || lowerContent.includes('successfully') || lowerContent.includes('complete') || content.includes('🎉')) {
        result.status = 'success';
    } else if (content.includes('❌') || lowerContent.includes('error') || lowerContent.includes('failed')) {
        result.status = 'error';
    } else if (content.includes('⚠️') || lowerContent.includes('warning') || lowerContent.includes('important')) {
        result.status = 'warning';
    } else if (content.includes('🔄') || lowerContent.includes('processing') || lowerContent.includes('loading')) {
        result.status = 'info';
    } else {
        result.status = 'info';
    }

    // Extract title (first line with emojis or formatting)
    const contentLines = content.split('\n').filter(line => line.trim());
    if (contentLines.length > 0) {
        const firstLine = contentLines[0];
        if (firstLine.includes('🎉') || firstLine.includes('✅') || firstLine.includes('📝') ||
            firstLine.includes('DRAFT') || firstLine.includes('PUBLISHED') || firstLine.includes('AREA')) {
            result.title = firstLine.replace(/[🎉🎯📝✅❌⚠️🔄]/g, '').replace(/\*\*/g, '').trim();
        }
    }

    // Detect message type
    if (lowerContent.includes('draft created') || lowerContent.includes('listing') ||
        (content.includes('Title:') && content.includes('Price:'))) {
        result.type = 'listing';
    } else if (lowerContent.includes('area') && (lowerContent.includes('changed') || lowerContent.includes('available'))) {
        result.type = 'area';
    } else if (result.title || result.status !== 'info') {
        result.type = 'status';
    }

    // Extract listing data
    if (result.type === 'listing') {
        const listingData: Array<{ key: string; value: string; icon?: any }> = [];

        const patterns = [
            { pattern: /(?:\*\*)?Title(?:\*\*)?:?\s*(.+)/i, key: 'Title', icon: DocumentTextIcon },
            { pattern: /(?:\*\*)?Brand(?:\*\*)?:?\s*(.+)/i, key: 'Brand', icon: TagIcon },
            { pattern: /(?:\*\*)?Price(?:\*\*)?:?\s*(.+)/i, key: 'Price', icon: CurrencyDollarIcon },
            { pattern: /(?:\*\*)?Condition(?:\*\*)?:?\s*(.+)/i, key: 'Condition', icon: CheckCircleIcon },
            { pattern: /(?:\*\*)?Platform(?:\*\*)?:?\s*(.+)/i, key: 'Platform', icon: BuildingStorefrontIcon },
            { pattern: /(?:\*\*)?Area(?:\*\*)?:?\s*(.+)/i, key: 'Area', icon: MapPinIcon },
            { pattern: /(?:\*\*)?Category(?:\*\*)?:?\s*(.+)/i, key: 'Category', icon: TagIcon },
            { pattern: /(?:\*\*)?Size(?:\*\*)?:?\s*(.+)/i, key: 'Size', icon: TruckIcon },
            { pattern: /(?:\*\*)?Color(?:\*\*)?:?\s*(.+)/i, key: 'Color', icon: SwatchIcon },
            { pattern: /(\d+)\s*images?/i, key: 'Images', icon: PhotoIcon },
        ];

        patterns.forEach(({ pattern, key, icon }) => {
            const match = content.match(pattern);
            if (match) {
                listingData.push({
                    key,
                    value: match[1].trim(),
                    icon
                });
            }
        });

        if (listingData.length > 0) {
            result.sections = [{ title: 'Listing Details', items: listingData }];
        }
    }

    // Extract area data
    if (result.type === 'area') {
        const areaData: Array<{ key: string; value: string; icon?: any }> = [];

        // Area change detection
        const areaChangeMatch = content.match(/Area.*?([A-Z]{2}).*?→.*?([A-Z]{2})/i);
        if (areaChangeMatch) {
            areaData.push({
                key: 'Area Change',
                value: `${areaChangeMatch[1]} → ${areaChangeMatch[2]}`,
                icon: ArrowRightIcon
            });
        }

        // Platform detection
        const platformMatch = content.match(/Platform.*?([A-Za-z]+)/);
        if (platformMatch) {
            areaData.push({
                key: 'Platform',
                value: platformMatch[1],
                icon: BuildingStorefrontIcon
            });
        }

        // Extract account information
        const accountPattern = /\*\*([A-Z]{2})\s*([^*]*?)\*\*[\s\S]*?Username:\s*([^\n]+)[\s\S]*?Email:\s*([^\n]+)[\s\S]*?User ID:\s*`([^`]+)`[\s\S]*?Status:\s*([^•\n]+)/g;
        let match;
        const accounts: Array<{ key: string; value: string; icon?: any }> = [];
        while ((match = accountPattern.exec(content)) !== null) {
            const isCurrent = match[2].includes('CURRENT');
            const status = match[6].includes('Connected') ? 'Connected' : 'Disconnected';

            accounts.push({
                key: `${match[1]} Account`,
                value: `${match[3].trim()} (${status})${isCurrent ? ' - CURRENT' : ''}`,
                icon: UserIcon
            });
        }

        if (areaData.length > 0) {
            result.sections?.push({ title: 'Area Information', items: areaData });
        }
        if (accounts.length > 0) {
            result.sections?.push({ title: 'Connected Accounts', items: accounts });
        }
    }

    // Extract bullet points and lists
    const bulletMatches = content.match(/^[•\-\*]\s*(.+)$/gm);
    if (bulletMatches) {
        result.lists?.push({
            type: 'bullet',
            items: bulletMatches.map(match => match.replace(/^[•\-\*]\s*/, '').trim())
        });
    }

    // Extract remaining content (remove processed parts)
    let remainingContent = content;

    // Simple approach: split by lines and filter out processed lines
    const lines = content.split('\n');
    const filteredLines: string[] = [];

    for (const line of lines) {
        let shouldKeep = true;

        // Skip title lines
        if (result.title && line.toLowerCase().includes(result.title.toLowerCase())) {
            shouldKeep = false;
        }

        // Skip listing field lines
        if (result.sections && result.sections[0]) {
            for (const item of result.sections[0].items) {
                const lowerLine = line.toLowerCase();
                const lowerKey = item.key.toLowerCase();
                const lowerValue = item.value.toLowerCase();

                if (lowerLine.includes(lowerKey) && lowerLine.includes(':') && lowerLine.includes(lowerValue)) {
                    shouldKeep = false;
                    break;
                }
            }
        }

        // Skip bullet point lines that were processed
        if (bulletMatches) {
            for (const match of bulletMatches) {
                if (line.trim() === match.trim()) {
                    shouldKeep = false;
                    break;
                }
            }
        }

        // Skip lines that are just markdown formatting
        if (line.trim().match(/^\*\*[^*]+\*\*$/) || line.trim() === '') {
            shouldKeep = false;
        }

        if (shouldKeep) {
            filteredLines.push(line);
        }
    }

    // Join remaining lines and clean up
    remainingContent = filteredLines.join('\n').replace(/\n{3,}/g, '\n\n').trim();

    if (remainingContent) {
        result.content = remainingContent;
    }

    return result;
};

// Status header component
const StatusHeader: React.FC<{ title: string; status: 'success' | 'error' | 'warning' | 'info' }> = ({ title, status }) => {
    const configs = {
        success: {
            icon: CheckCircleIcon,
            bgColor: 'bg-green-50',
            borderColor: 'border-green-200',
            textColor: 'text-green-800',
            iconColor: 'text-green-600'
        },
        error: {
            icon: XCircleIcon,
            bgColor: 'bg-red-50',
            borderColor: 'border-red-200',
            textColor: 'text-red-800',
            iconColor: 'text-red-600'
        },
        warning: {
            icon: ExclamationTriangleIcon,
            bgColor: 'bg-yellow-50',
            borderColor: 'border-yellow-200',
            textColor: 'text-yellow-800',
            iconColor: 'text-yellow-600'
        },
        info: {
            icon: InformationCircleIcon,
            bgColor: 'bg-blue-50',
            borderColor: 'border-blue-200',
            textColor: 'text-blue-800',
            iconColor: 'text-blue-600'
        }
    };

    const config = configs[status];
    const IconComponent = config.icon;

    return (
        <div className={`${config.bgColor} ${config.borderColor} border rounded-lg p-4 mb-4`}>
            <div className="flex items-center">
                <IconComponent className={`h-6 w-6 ${config.iconColor} mr-3`} />
                <h3 className={`text-lg font-semibold ${config.textColor}`}>{title}</h3>
            </div>
        </div>
    );
};

// Data section component
const DataSection: React.FC<{
    title: string;
    items: Array<{ key: string; value: string; icon?: any }>
}> = ({ title, items }) => {
    return (
        <div className="mb-6">
            <h4 className="text-sm font-medium text-gray-900 mb-3">{title}</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {items.map((item, index) => {
                    const IconComponent = item.icon;

                    // Special styling for prices
                    const isPrice = item.key.toLowerCase().includes('price');
                    const priceClass = isPrice ? 'text-green-700 font-bold' : 'text-gray-900 font-medium';

                    return (
                        <div key={index} className="flex items-center space-x-3 p-3 bg-gray-50 rounded-lg">
                            {IconComponent && <IconComponent className="h-5 w-5 text-gray-500 flex-shrink-0" />}
                            <div className="min-w-0 flex-1">
                                <div className="text-xs text-gray-500 uppercase tracking-wide font-medium">
                                    {item.key}
                                </div>
                                <div className={`text-sm ${priceClass} truncate`}>
                                    {item.value}
                                </div>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
};

// List component
const ListComponent: React.FC<{
    type: 'bullet' | 'numbered';
    items: string[]
}> = ({ type, items }) => {
    return (
        <div className="mb-4">
            <ul className={type === 'numbered' ? 'list-decimal list-inside space-y-2' : 'space-y-2'}>
                {items.map((item, index) => {
                    // Special styling for different item types
                    let icon = null;
                    let itemClass = 'text-gray-700';

                    if (item.includes('✅')) {
                        icon = <CheckCircleIcon className="h-4 w-4 text-green-500 mr-2 flex-shrink-0" />;
                        itemClass = 'text-green-700';
                    } else if (item.includes('→')) {
                        icon = <ArrowRightIcon className="h-4 w-4 text-blue-500 mr-2 flex-shrink-0" />;
                        itemClass = 'text-blue-700';
                    } else if (item.includes('❌')) {
                        icon = <XCircleIcon className="h-4 w-4 text-red-500 mr-2 flex-shrink-0" />;
                        itemClass = 'text-red-700';
                    }

                    return (
                        <li key={index} className="flex items-start">
                            {icon || (type === 'bullet' ? <span className="w-2 h-2 bg-gray-400 rounded-full mr-3 mt-2 flex-shrink-0"></span> : null)}
                            <span className={`text-sm ${itemClass} leading-relaxed`}>
                                {item.replace(/[✅❌]/g, '').trim()}
                            </span>
                        </li>
                    );
                })}
            </ul>
        </div>
    );
};

// Field update component
const FieldUpdateCard: React.FC<{ field_change: any; listing: any }> = ({ field_change, listing }) => {
    return (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-emerald-50 to-green-50 px-4 py-3 border-b border-slate-200">
                <div className="flex items-center">
                    <CheckCircleIcon className="h-5 w-5 text-emerald-600 mr-2" />
                    <div>
                        <h3 className="text-sm font-semibold text-slate-700">Field Updated Successfully</h3>
                        <p className="text-xs text-slate-500">{field_change.field_name} has been changed</p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                {/* Change highlight */}
                <div className="bg-emerald-50 rounded-lg p-3 mb-4 border border-emerald-100">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center">
                            <ArrowRightIcon className="h-4 w-4 text-emerald-600 mr-2" />
                            <span className="text-sm font-semibold text-emerald-700">
                                {field_change.field_name}: {field_change.old_value} → {field_change.new_value}
                            </span>
                        </div>
                    </div>
                </div>

                {/* Updated listing info */}
                <div className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                    <h4 className="text-sm font-semibold text-slate-700 mb-2">Updated Listing</h4>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                        <div><span className="text-slate-500">Title:</span> <span className="font-medium">{listing.title}</span></div>
                        <div><span className="text-slate-500">Price:</span> <span className="font-medium">${listing.listing_price}</span></div>
                        <div><span className="text-slate-500">Brand:</span> <span className="font-medium">{listing.brand}</span></div>
                        <div><span className="text-slate-500">Condition:</span> <span className="font-medium">{listing.condition}</span></div>
                    </div>
                </div>
            </div>
        </div>
    );
};

// Listing component with improved layout for title and description
const ListingCard: React.FC<{ listing: any; headerTitle?: string }> = ({ listing, headerTitle }) => {
    return (
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-slate-50 to-sky-50 px-4 py-3 border-b border-slate-200">
                <div className="flex items-center">
                    <CheckCircleIcon className="h-5 w-5 text-sky-600 mr-2" />
                    <div>
                        <h3 className="text-sm font-semibold text-slate-700">{headerTitle || 'Listing Draft Created!'}</h3>
                        <p className="text-xs text-slate-500">Review your listing details below</p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                {/* Title - Full width, prominent */}
                <div className="mb-4">
                    <div className="flex items-center mb-1">
                        <DocumentTextIcon className="h-4 w-4 text-slate-500 mr-2" />
                        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Title</span>
                    </div>
                    <h2 className="text-lg font-semibold text-slate-800 leading-snug">{listing.title}</h2>
                </div>

                {/* Key Details - 2 column grid */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
                    <div className="bg-emerald-50 rounded-lg p-3 text-center border border-emerald-100">
                        <CurrencyDollarIcon className="h-5 w-5 text-emerald-600 mx-auto mb-1" />
                        <div className="text-xs text-emerald-600 font-medium">Listing Price</div>
                        <div className="text-sm font-semibold text-emerald-700">${listing.listing_price}</div>
                    </div>

                    <div className="bg-slate-50 rounded-lg p-3 text-center border border-slate-100">
                        <TagIcon className="h-5 w-5 text-slate-600 mx-auto mb-1" />
                        <div className="text-xs text-slate-600 font-medium">Original Price</div>
                        <div className="text-sm font-semibold text-slate-700">${listing.original_price}</div>
                    </div>

                    <div className="bg-sky-50 rounded-lg p-3 text-center border border-sky-100">
                        <CheckCircleIcon className="h-5 w-5 text-sky-600 mx-auto mb-1" />
                        <div className="text-xs text-sky-600 font-medium">Condition</div>
                        <div className="text-xs font-semibold text-sky-700">{listing.condition}</div>
                    </div>

                    <div className="bg-violet-50 rounded-lg p-3 text-center border border-violet-100">
                        <BuildingStorefrontIcon className="h-5 w-5 text-violet-600 mx-auto mb-1" />
                        <div className="text-xs text-violet-600 font-medium">Platform</div>
                        <div className="text-xs font-semibold text-violet-700">{listing.platform} ({listing.area})</div>
                    </div>
                </div>

                {/* Additional Details - 2 column grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mb-4">
                    <div className="space-y-2">
                        <div className="flex items-center space-x-2">
                            <TagIcon className="h-4 w-4 text-slate-400" />
                            <span className="text-xs text-slate-500">Brand:</span>
                            <span className="text-xs font-medium text-slate-700">{listing.brand}</span>
                        </div>

                        <div className="flex items-center space-x-2">
                            <TruckIcon className="h-4 w-4 text-slate-400" />
                            <span className="text-xs text-slate-500">Size:</span>
                            <span className="text-xs font-medium text-slate-700">{listing.size}</span>
                        </div>

                        <div className="flex items-center space-x-2">
                            <TagIcon className="h-4 w-4 text-slate-400" />
                            <span className="text-xs text-slate-500">Category:</span>
                            <span className="text-xs font-medium text-slate-700">{listing.category}</span>
                        </div>
                    </div>

                    <div className="space-y-2">
                        <div className="flex items-center space-x-2">
                            <SwatchIcon className="h-4 w-4 text-slate-400" />
                            <span className="text-xs text-slate-500">Primary Color:</span>
                            <span className="text-xs font-medium text-slate-700">{listing.primary_color}</span>
                        </div>

                        <div className="flex items-center space-x-2">
                            <SwatchIcon className="h-4 w-4 text-slate-400" />
                            <span className="text-xs text-slate-500">Secondary Color:</span>
                            <span className="text-xs font-medium text-slate-700">{listing.secondary_color}</span>
                        </div>

                        <div className="flex items-center space-x-2">
                            <PhotoIcon className="h-4 w-4 text-slate-400" />
                            <span className="text-xs text-slate-500">Images:</span>
                            <span className="text-xs font-medium text-slate-700">{listing.images_count} uploaded</span>
                        </div>
                    </div>
                </div>

                {/* Description - Full width with more space */}
                <div className="mb-4">
                    <div className="flex items-center mb-2">
                        <DocumentTextIcon className="h-4 w-4 text-slate-500 mr-2" />
                        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Description</span>
                    </div>
                    <div className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                        <p className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                            {listing.description}
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

// Available areas component
const AvailableAreasCard: React.FC<{ areas: any }> = ({ areas }) => {
    return (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-slate-50 to-blue-50 px-4 py-3 border-b border-slate-200">
                <div className="flex items-center">
                    <GlobeAltIcon className="h-5 w-5 text-blue-600 mr-2" />
                    <div>
                        <h3 className="text-sm font-semibold text-slate-700">Available {areas.platform} Areas</h3>
                        <p className="text-xs text-slate-500">{areas.accounts.length} connected account(s)</p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                {/* Current area highlight */}
                <div className="bg-blue-50 rounded-lg p-3 mb-4 border border-blue-100">
                    <div className="flex items-center justify-center">
                        <MapPinIcon className="h-5 w-5 text-blue-600 mr-2" />
                        <span className="text-sm font-semibold text-blue-700">Current: {areas.current_area}</span>
                    </div>
                </div>

                {/* Accounts grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {areas.accounts.map((account: any, index: number) => (
                        <div
                            key={index}
                            className={`rounded-lg p-3 border ${account.is_current === '🎯 CURRENT'
                                ? 'bg-blue-50 border-blue-200'
                                : 'bg-slate-50 border-slate-200'
                                }`}
                        >
                            <div className="flex items-center justify-between mb-2">
                                <div className="flex items-center">
                                    <MapPinIcon className="h-4 w-4 text-slate-500 mr-1" />
                                    <span className="text-sm font-semibold text-slate-700">
                                        {account.area}
                                    </span>
                                    {account.is_current === '🎯 CURRENT' && (
                                        <span className="ml-2 px-2 py-0.5 text-xs bg-blue-600 text-white rounded-full">
                                            CURRENT
                                        </span>
                                    )}
                                </div>
                                <span className={`text-xs px-2 py-0.5 rounded-full ${account.status.includes('Connected')
                                    ? 'bg-green-100 text-green-700'
                                    : 'bg-red-100 text-red-700'
                                    }`}>
                                    {account.status.includes('Connected') ? 'Connected' : 'Disconnected'}
                                </span>
                            </div>

                            <div className="space-y-1">
                                <div className="flex items-center text-xs text-slate-600">
                                    <UserIcon className="h-3 w-3 mr-1" />
                                    <span>{account.username}</span>
                                </div>
                                <div className="flex items-center text-xs text-slate-600">
                                    <Cog6ToothIcon className="h-3 w-3 mr-1" />
                                    <span className="font-mono">{account.marketplace_user_id.slice(0, 8)}...</span>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
};

// Area change component
const AreaChangeCard: React.FC<{ area_change: any }> = ({ area_change }) => {
    return (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-slate-50 to-blue-50 px-4 py-3 border-b border-slate-200">
                <div className="flex items-center">
                    <MapPinIcon className="h-5 w-5 text-blue-600 mr-2" />
                    <div>
                        <h3 className="text-sm font-semibold text-slate-700">Area Changed Successfully</h3>
                        <p className="text-xs text-slate-500">Your marketplace area has been updated</p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                <div className="flex items-center justify-center space-x-3 mb-4">
                    <div className="text-center">
                        <div className="bg-slate-100 rounded-full p-3 mb-1">
                            <MapPinIcon className="h-6 w-6 text-slate-500 mx-auto" />
                        </div>
                        <div className="text-sm font-semibold text-slate-700">{area_change.from_area}</div>
                        <div className="text-xs text-slate-500">Previous</div>
                    </div>

                    <ArrowRightIcon className="h-5 w-5 text-blue-500" />

                    <div className="text-center">
                        <div className="bg-blue-100 rounded-full p-3 mb-1">
                            <MapPinIcon className="h-6 w-6 text-blue-600 mx-auto" />
                        </div>
                        <div className="text-sm font-semibold text-blue-700">{area_change.to_area}</div>
                        <div className="text-xs text-blue-600">Current</div>
                    </div>
                </div>

                <div className="bg-blue-50 rounded-lg p-3 border border-blue-100">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        <div>
                            <div className="text-xs text-blue-600 font-medium">Platform</div>
                            <div className="text-sm font-semibold text-blue-700">{area_change.platform}</div>
                        </div>
                        <div>
                            <div className="text-xs text-blue-600 font-medium">Account</div>
                            <div className="text-xs font-semibold text-blue-700">{area_change.account_username}</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

// Field Validation Card Component
const FieldValidationCard: React.FC<{ validation: any; listing: any }> = ({ validation, listing }) => {
    const isValid = validation.is_valid;
    const hasWarnings = validation.warnings?.length > 0;
    const hasErrors = validation.errors?.length > 0;
    const hasSuggestions = validation.suggestions?.length > 0;

    return (
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            {/* Header */}
            <div className={`px-4 py-3 border-b border-slate-200 ${isValid
                ? hasWarnings
                    ? 'bg-gradient-to-r from-yellow-50 to-orange-50'
                    : 'bg-gradient-to-r from-green-50 to-emerald-50'
                : 'bg-gradient-to-r from-red-50 to-pink-50'
                }`}>
                <div className="flex items-center">
                    {isValid ? (
                        <ShieldCheckIcon className={`h-5 w-5 mr-2 ${hasWarnings ? 'text-yellow-600' : 'text-green-600'}`} />
                    ) : (
                        <ExclamationCircleIcon className="h-5 w-5 text-red-600 mr-2" />
                    )}
                    <div>
                        <h3 className={`text-sm font-semibold ${isValid
                            ? hasWarnings ? 'text-yellow-700' : 'text-green-700'
                            : 'text-red-700'
                            }`}>
                            {validation.field_name.replace('_', ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())} Validation
                        </h3>
                        <p className={`text-xs ${isValid
                            ? hasWarnings ? 'text-yellow-600' : 'text-green-600'
                            : 'text-red-600'
                            }`}>
                            {isValid
                                ? hasWarnings
                                    ? 'Valid with suggestions for improvement'
                                    : 'Field is valid and ready to use'
                                : 'Field needs correction before saving'
                            }
                        </p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                {/* Current Value */}
                <div className="mb-4">
                    <div className="flex items-center mb-2">
                        <DocumentTextIcon className="h-4 w-4 text-slate-500 mr-2" />
                        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Current Value</span>
                    </div>
                    <div className="bg-slate-50 rounded-lg p-3 border border-slate-100">
                        <p className="text-sm text-slate-700 font-medium">{validation.field_value}</p>
                    </div>
                </div>

                {/* Formatted Value (if different) */}
                {validation.formatted_value !== validation.field_value && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <SparklesIcon className="h-4 w-4 text-blue-500 mr-2" />
                            <span className="text-xs font-medium text-blue-500 uppercase tracking-wide">Suggested Format</span>
                        </div>
                        <div className="bg-blue-50 rounded-lg p-3 border border-blue-100">
                            <p className="text-sm text-blue-700 font-medium">{validation.formatted_value}</p>
                        </div>
                    </div>
                )}

                {/* Errors */}
                {hasErrors && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <XCircleIcon className="h-4 w-4 text-red-500 mr-2" />
                            <span className="text-xs font-medium text-red-500 uppercase tracking-wide">Errors</span>
                        </div>
                        <div className="space-y-2">
                            {validation.errors.map((error: string, index: number) => (
                                <div key={index} className="bg-red-50 rounded-lg p-3 border border-red-100">
                                    <p className="text-xs text-red-700">{error}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Warnings */}
                {hasWarnings && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <ExclamationTriangleIcon className="h-4 w-4 text-yellow-500 mr-2" />
                            <span className="text-xs font-medium text-yellow-500 uppercase tracking-wide">Suggestions</span>
                        </div>
                        <div className="space-y-2">
                            {validation.warnings.map((warning: string, index: number) => (
                                <div key={index} className="bg-yellow-50 rounded-lg p-3 border border-yellow-100">
                                    <p className="text-xs text-yellow-700">{warning}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Suggestions */}
                {hasSuggestions && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <LightBulbIcon className="h-4 w-4 text-blue-500 mr-2" />
                            <span className="text-xs font-medium text-blue-500 uppercase tracking-wide">Recommendations</span>
                        </div>
                        <div className="space-y-2">
                            {validation.suggestions.map((suggestion: string, index: number) => (
                                <div key={index} className="bg-blue-50 rounded-lg p-3 border border-blue-100">
                                    <p className="text-xs text-blue-700">{suggestion}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Current Listing Preview */}
                <div className="mt-4 pt-4 border-t border-slate-100">
                    <div className="flex items-center mb-2">
                        <CheckCircleIcon className="h-4 w-4 text-slate-500 mr-2" />
                        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Current Listing</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                        <div><span className="text-slate-500">Title:</span> <span className="font-medium">{listing.title}</span></div>
                        <div><span className="text-slate-500">Brand:</span> <span className="font-medium">{listing.brand}</span></div>
                        <div><span className="text-slate-500">Price:</span> <span className="font-medium">${listing.listing_price}</span></div>
                        <div><span className="text-slate-500">Condition:</span> <span className="font-medium">{listing.condition}</span></div>
                    </div>
                </div>
            </div>
        </div>
    );
};

// Field Suggestions Card Component
const FieldSuggestionsCard: React.FC<{ field_suggestions: any; listing: any }> = ({ field_suggestions, listing }) => {
    const hasSuggestions = field_suggestions.suggestions?.length > 0;
    const hasExamples = field_suggestions.examples?.length > 0;
    const hasTips = field_suggestions.tips?.length > 0;

    return (
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 px-4 py-3 border-b border-slate-200">
                <div className="flex items-center">
                    <LightBulbIcon className="h-5 w-5 text-blue-600 mr-2" />
                    <div>
                        <h3 className="text-sm font-semibold text-blue-700">
                            {field_suggestions.field_name.replace('_', ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())} Suggestions
                        </h3>
                        <p className="text-xs text-blue-600">Smart recommendations to improve your listing</p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                {/* Suggestions */}
                {hasSuggestions && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <SparklesIcon className="h-4 w-4 text-indigo-500 mr-2" />
                            <span className="text-xs font-medium text-indigo-500 uppercase tracking-wide">Suggested Values</span>
                        </div>
                        <div className="grid grid-cols-1 gap-2">
                            {field_suggestions.suggestions.map((suggestion: string, index: number) => (
                                <div key={index} className="bg-indigo-50 rounded-lg p-3 border border-indigo-100">
                                    <p className="text-sm text-indigo-700 font-medium">{suggestion}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Examples */}
                {hasExamples && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <DocumentDuplicateIcon className="h-4 w-4 text-green-500 mr-2" />
                            <span className="text-xs font-medium text-green-500 uppercase tracking-wide">Examples</span>
                        </div>
                        <div className="space-y-2">
                            {field_suggestions.examples.map((example: string, index: number) => (
                                <div key={index} className="bg-green-50 rounded-lg p-3 border border-green-100">
                                    <p className="text-xs text-green-700 italic">"{example}"</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Tips */}
                {hasTips && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <InformationCircleIcon className="h-4 w-4 text-amber-500 mr-2" />
                            <span className="text-xs font-medium text-amber-500 uppercase tracking-wide">Pro Tips</span>
                        </div>
                        <div className="space-y-2">
                            {field_suggestions.tips.map((tip: string, index: number) => (
                                <div key={index} className="bg-amber-50 rounded-lg p-3 border border-amber-100">
                                    <p className="text-xs text-amber-700">💡 {tip}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Current Listing Preview */}
                <div className="mt-4 pt-4 border-t border-slate-100">
                    <div className="flex items-center mb-2">
                        <CheckCircleIcon className="h-4 w-4 text-slate-500 mr-2" />
                        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Current Listing</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                        <div><span className="text-slate-500">Title:</span> <span className="font-medium">{listing.title}</span></div>
                        <div><span className="text-slate-500">Brand:</span> <span className="font-medium">{listing.brand}</span></div>
                        <div><span className="text-slate-500">Price:</span> <span className="font-medium">${listing.listing_price}</span></div>
                        <div><span className="text-slate-500">Condition:</span> <span className="font-medium">{listing.condition}</span></div>
                    </div>
                </div>
            </div>
        </div>
    );
};

// Bulk Update Results Card Component
const BulkUpdateCard: React.FC<{ bulk_results: any; listing: any }> = ({ bulk_results, listing }) => {
    const hasSuccessful = bulk_results.successful_updates?.length > 0;
    const hasFailed = bulk_results.failed_updates?.length > 0;
    const hasWarnings = bulk_results.warnings?.length > 0;

    return (
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            {/* Header */}
            <div className={`px-4 py-3 border-b border-slate-200 ${hasFailed
                ? 'bg-gradient-to-r from-yellow-50 to-orange-50'
                : 'bg-gradient-to-r from-green-50 to-emerald-50'
                }`}>
                <div className="flex items-center">
                    <QueueListIcon className={`h-5 w-5 mr-2 ${hasFailed ? 'text-yellow-600' : 'text-green-600'}`} />
                    <div>
                        <h3 className={`text-sm font-semibold ${hasFailed ? 'text-yellow-700' : 'text-green-700'}`}>
                            Bulk Update Results
                        </h3>
                        <p className={`text-xs ${hasFailed ? 'text-yellow-600' : 'text-green-600'}`}>
                            {bulk_results.successful_updates.length} of {bulk_results.total_fields} fields updated successfully
                        </p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                {/* Successful Updates */}
                {hasSuccessful && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <CheckCircleIcon className="h-4 w-4 text-green-500 mr-2" />
                            <span className="text-xs font-medium text-green-500 uppercase tracking-wide">
                                Successful Updates ({bulk_results.successful_updates.length})
                            </span>
                        </div>
                        <div className="space-y-2">
                            {bulk_results.successful_updates.map((update: any, index: number) => (
                                <div key={index} className="bg-green-50 rounded-lg p-3 border border-green-100">
                                    <div className="flex items-center justify-between">
                                        <span className="text-xs font-medium text-green-700">
                                            {update.field.replace('_', ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())}
                                        </span>
                                        <div className="flex items-center text-xs text-green-600">
                                            <span className="line-through mr-2">{update.old_value}</span>
                                            <ArrowRightIcon className="h-3 w-3 mx-1" />
                                            <span className="font-medium">{update.new_value}</span>
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Failed Updates */}
                {hasFailed && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <XCircleIcon className="h-4 w-4 text-red-500 mr-2" />
                            <span className="text-xs font-medium text-red-500 uppercase tracking-wide">
                                Failed Updates ({bulk_results.failed_updates.length})
                            </span>
                        </div>
                        <div className="space-y-2">
                            {bulk_results.failed_updates.map((update: any, index: number) => (
                                <div key={index} className="bg-red-50 rounded-lg p-3 border border-red-100">
                                    <div className="flex items-center justify-between mb-1">
                                        <span className="text-xs font-medium text-red-700">
                                            {update.field.replace('_', ' ').replace(/\b\w/g, (l: string) => l.toUpperCase())}
                                        </span>
                                        <span className="text-xs text-red-600 font-mono">{update.value}</span>
                                    </div>
                                    <p className="text-xs text-red-600">{update.error}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Warnings */}
                {hasWarnings && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <ExclamationTriangleIcon className="h-4 w-4 text-yellow-500 mr-2" />
                            <span className="text-xs font-medium text-yellow-500 uppercase tracking-wide">Warnings</span>
                        </div>
                        <div className="space-y-2">
                            {bulk_results.warnings.map((warning: string, index: number) => (
                                <div key={index} className="bg-yellow-50 rounded-lg p-3 border border-yellow-100">
                                    <p className="text-xs text-yellow-700">{warning}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Updated Listing Preview - Full Details */}
                <div className="mt-4 pt-4 border-t border-slate-100">
                    <div className="flex items-center mb-3">
                        <CheckCircleIcon className="h-4 w-4 text-slate-500 mr-2" />
                        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Updated Listing Preview</span>
                    </div>

                    {/* Title - Full width, prominent */}
                    <div className="mb-3">
                        <div className="flex items-center mb-1">
                            <DocumentTextIcon className="h-3 w-3 text-slate-400 mr-1" />
                            <span className="text-xs text-slate-500">Title</span>
                        </div>
                        <h3 className="text-sm font-semibold text-slate-800">{listing.title}</h3>
                    </div>

                    {/* Key Details Grid */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mb-3">
                        <div className="bg-emerald-50 rounded p-2 text-center border border-emerald-100">
                            <div className="text-xs text-emerald-600 font-medium">Listing Price</div>
                            <div className="text-sm font-semibold text-emerald-700">${listing.listing_price}</div>
                        </div>
                        <div className="bg-slate-50 rounded p-2 text-center border border-slate-100">
                            <div className="text-xs text-slate-600 font-medium">Original Price</div>
                            <div className="text-sm font-semibold text-slate-700">${listing.original_price}</div>
                        </div>
                        <div className="bg-sky-50 rounded p-2 text-center border border-sky-100">
                            <div className="text-xs text-sky-600 font-medium">Condition</div>
                            <div className="text-xs font-semibold text-sky-700">{listing.condition}</div>
                        </div>
                        <div className="bg-purple-50 rounded p-2 text-center border border-purple-100">
                            <div className="text-xs text-purple-600 font-medium">Platform</div>
                            <div className="text-xs font-semibold text-purple-700">{listing.platform}</div>
                        </div>
                    </div>

                    {/* Additional Details */}
                    <div className="grid grid-cols-2 gap-2 text-xs">
                        <div><span className="text-slate-500">Brand:</span> <span className="font-medium">{listing.brand}</span></div>
                        <div><span className="text-slate-500">Category:</span> <span className="font-medium">{listing.category}</span></div>
                        <div><span className="text-slate-500">Size:</span> <span className="font-medium">{listing.size}</span></div>
                        <div><span className="text-slate-500">Primary Color:</span> <span className="font-medium">{listing.primary_color}</span></div>
                        <div><span className="text-slate-500">Secondary Color:</span> <span className="font-medium">{listing.secondary_color}</span></div>
                        <div><span className="text-slate-500">Images:</span> <span className="font-medium">{listing.images_count} uploaded</span></div>
                    </div>

                    {/* Description */}
                    {listing.description && listing.description !== 'No description' && (
                        <div className="mt-3">
                            <div className="flex items-center mb-1">
                                <DocumentTextIcon className="h-3 w-3 text-slate-400 mr-1" />
                                <span className="text-xs text-slate-500">Description</span>
                            </div>
                            <div className="bg-slate-50 rounded p-2 border border-slate-100">
                                <p className="text-xs text-slate-600 leading-relaxed line-clamp-3">
                                    {listing.description}
                                </p>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

// Editing Templates Card Component
const EditingTemplatesCard: React.FC<{ templates: any; listing: any }> = ({ templates, listing }) => {
    const hasTemplates = templates.templates?.length > 0;
    const hasQuickActions = templates.quick_actions?.length > 0;

    return (
        <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
            {/* Header */}
            <div className="bg-gradient-to-r from-purple-50 to-pink-50 px-4 py-3 border-b border-slate-200">
                <div className="flex items-center">
                    <DocumentDuplicateIcon className="h-5 w-5 text-purple-600 mr-2" />
                    <div>
                        <h3 className="text-sm font-semibold text-purple-700">
                            {templates.template_type.replace(/\b\w/g, (l: string) => l.toUpperCase())} Templates
                        </h3>
                        <p className="text-xs text-purple-600">Professional templates to enhance your listings</p>
                    </div>
                </div>
            </div>

            <div className="p-4">
                {/* Templates */}
                {hasTemplates && (
                    <div className="mb-4">
                        <div className="flex items-center mb-3">
                            <SparklesIcon className="h-4 w-4 text-purple-500 mr-2" />
                            <span className="text-xs font-medium text-purple-500 uppercase tracking-wide">Available Templates</span>
                        </div>
                        <div className="space-y-3">
                            {templates.templates.map((template: any, index: number) => (
                                <div key={index} className="bg-purple-50 rounded-lg p-4 border border-purple-100">
                                    <h4 className="text-sm font-semibold text-purple-700 mb-2">{template.name}</h4>
                                    <div className="space-y-2">
                                        {Object.entries(template.fields).map(([key, value]: [string, any]) => (
                                            <div key={key} className="bg-white rounded p-2 border border-purple-200">
                                                <div className="flex items-center mb-1">
                                                    <span className="text-xs font-medium text-purple-600 uppercase tracking-wide">
                                                        {key.replace('_', ' ')}:
                                                    </span>
                                                </div>
                                                <p className="text-xs text-slate-700 italic">"{value}"</p>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Quick Actions */}
                {hasQuickActions && (
                    <div className="mb-4">
                        <div className="flex items-center mb-2">
                            <LightBulbIcon className="h-4 w-4 text-blue-500 mr-2" />
                            <span className="text-xs font-medium text-blue-500 uppercase tracking-wide">Quick Actions</span>
                        </div>
                        <div className="grid grid-cols-1 gap-2">
                            {templates.quick_actions.map((action: string, index: number) => (
                                <div key={index} className="bg-blue-50 rounded-lg p-3 border border-blue-100">
                                    <p className="text-xs text-blue-700 font-medium">⚡ {action}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Current Listing Preview */}
                <div className="mt-4 pt-4 border-t border-slate-100">
                    <div className="flex items-center mb-2">
                        <CheckCircleIcon className="h-4 w-4 text-slate-500 mr-2" />
                        <span className="text-xs font-medium text-slate-500 uppercase tracking-wide">Current Listing</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                        <div><span className="text-slate-500">Title:</span> <span className="font-medium">{listing.title}</span></div>
                        <div><span className="text-slate-500">Brand:</span> <span className="font-medium">{listing.brand}</span></div>
                        <div><span className="text-slate-500">Price:</span> <span className="font-medium">${listing.listing_price}</span></div>
                        <div><span className="text-slate-500">Condition:</span> <span className="font-medium">{listing.condition}</span></div>
                    </div>
                </div>
            </div>
        </div>
    );
};

// Main message parser component
const MessageParser: React.FC<MessageParserProps> = ({ content, structured_data }) => {
    // Debug logging
    console.log('🔍 MessageParser received:', {
        hasStructuredData: !!structured_data,
        type: structured_data?.type,
        title: structured_data?.title,
        contentLength: content?.length,
        contentPreview: content?.substring(0, 100) + '...'
    });

    // If we have structured data, use it for rich display
    if (structured_data) {
        console.log('✅ Using structured data for type:', structured_data.type);
        switch (structured_data.type) {
            case 'listing':
            case 'listing_edit':
                return (
                    <div className="space-y-4">
                        <ListingCard
                            listing={structured_data.listing}
                            headerTitle={structured_data.title || (structured_data.type === 'listing_edit' ? 'Current Draft - Ready to Edit' : undefined)}
                        />
                        {structured_data.type === 'listing_edit' && (
                            <div className="text-xs text-slate-600 leading-relaxed">
                                💡 You can edit any field - just tell me what you'd like to change! For example: "change title to..." or "set price to $25" or "update description to..."
                            </div>
                        )}
                        {content && structured_data.type !== 'listing_edit' && structured_data.type !== 'listing' && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );

            case 'field_update':
                return (
                    <div className="space-y-4">
                        <FieldUpdateCard
                            field_change={structured_data.field_change}
                            listing={structured_data.listing}
                        />
                        {content && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );

            case 'field_validation':
                return (
                    <div className="space-y-4">
                        <FieldValidationCard
                            validation={structured_data.validation}
                            listing={structured_data.listing}
                        />
                        {content && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );

            case 'field_suggestions':
                return (
                    <div className="space-y-4">
                        <FieldSuggestionsCard
                            field_suggestions={structured_data.field_suggestions}
                            listing={structured_data.listing}
                        />
                        {content && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );

            case 'bulk_update':
                return (
                    <div className="space-y-4">
                        <BulkUpdateCard
                            bulk_results={structured_data.bulk_results}
                            listing={structured_data.listing}
                        />
                        {content && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );

            case 'editing_templates':
                return (
                    <div className="space-y-4">
                        <EditingTemplatesCard
                            templates={structured_data.templates}
                            listing={structured_data.listing}
                        />
                        {content && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );

            case 'area_change':
                return (
                    <div className="space-y-4">
                        <AreaChangeCard area_change={structured_data.area_change} />
                        {content && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );

            case 'available_areas':
                return (
                    <div className="space-y-4">
                        <AvailableAreasCard areas={structured_data.areas} />
                        {content && (
                            <div className="text-xs text-slate-600 leading-relaxed whitespace-pre-wrap">
                                {content}
                            </div>
                        )}
                    </div>
                );
        }
    }

    // Fallback to parsed content if no structured data
    const parsed = parseMessage(content);

    return (
        <div className="space-y-4">
            {/* Status Header */}
            {parsed.title && parsed.status && (
                <StatusHeader title={parsed.title} status={parsed.status} />
            )}

            {/* Data Sections */}
            {parsed.sections?.map((section, index) => (
                <DataSection
                    key={index}
                    title={section.title}
                    items={section.items}
                />
            ))}

            {/* Lists */}
            {parsed.lists?.map((list, index) => (
                <ListComponent
                    key={index}
                    type={list.type}
                    items={list.items}
                />
            ))}

            {/* Remaining Content */}
            {parsed.content && (
                <div className="prose prose-sm max-w-none">
                    <div className="text-sm text-gray-700 leading-relaxed whitespace-pre-wrap">
                        {parsed.content}
                    </div>
                </div>
            )}
        </div>
    );
};

export default MessageParser; 