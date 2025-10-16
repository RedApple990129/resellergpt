# Crosslisting Web API Documentation

## SERVER URLS
- AUTH_SERVER=https://dev-auth.crosslisting.com
- CL_TEST_SERVER=https://app-dev-server.crosslisting.com
- PSK_TEST_SERVER=https://tester-server.poshsidekick.com

## Table of Contents
1. [User Authentication](#user-authentication)
2. [Get User's Listings (CL & PSK)](#get-users-listings-cl--psk)
3. [Update Listing Info (CL & PSK)](#update-listing-info-cl--psk)
4. [Get Listing Performance](#get-listing-performance)
5. [Create/Edit Promotions or Offers (PSK)](#createedit-promotions-or-offers-psk)
6. [Schedule an Auction (PSK)](#schedule-an-auction-psk)
7. [Post/Cross-post a Listing (CL)](#postcross-post-a-listing-cl)

---

## User Authentication

### Authentication Flow
The application uses JWT-based authentication with access and refresh tokens.

#### Login
- **POST** `/userLogin`
- **Description:** User login with email/password
- **Body:** `{ username, password }`
- **Response:** `{ success: boolean, data: { accessToken, refreshToken, user } }`

---

## Get User's Listings (CL & PSK)

### Crosslisting (CL) - Get Inventories
- **GET** `/getInventories`
- **Description:** Get all inventories with pagination and filters
- **Query Parameters:** `{ userId, status, offset, limit, sortBy, searchStr?, marketPlace?, showActionRequired?, filterModeListedOn? }`
- **Response:** `{ success: boolean, data: { items: [], total: number } }`

- **GET** `/getActiveListings`
- **Description:** Get active listings
- **Query Parameters:** `{ userId, offset, limit }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getInvalidInventories`
- **Description:** Get invalid inventories
- **Query Parameters:** `{ userId }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getInventoryItemById`
- **Description:** Get specific inventory item
- **Query Parameters:** `{ inventoryId }`
- **Response:** `{ success: boolean, data: { item } }`

- **GET** `/findDuplicateItem`
- **Description:** Find duplicate items
- **Query Parameters:** `{ userId, market, itemId }`
- **Response:** `{ success: boolean, data: { duplicates: [] } }`

### Poshmark (PSK) - Get Closets
- **GET** `/getPoshmarkClosets`
- **Description:** Get Poshmark closets/items
- **Query Parameters:** `{ pmUserId, sortBy, maxId, query }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getPoshmarkItemDetails`
- **Description:** Get Poshmark item details
- **Query Parameters:** `{ pmUserId, itemId }`
- **Response:** `{ success: boolean, data: { item } }`

### Other Marketplaces
- **GET** `/getMercariClosets`
- **Description:** Get Mercari closets
- **Query Parameters:** `{ mcrUserId, sortBy, sortType, page, keyword? }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getDepopSellingItems`
- **Description:** Get Depop closets
- **Query Parameters:** `{ dpUserId }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getEbayClosets`
- **Description:** Get eBay closets
- **Query Parameters:** `{ ebayUserId, page?, startTimeFrom?, startTimeTo?, query?, offset?, limit? }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getGrailedClosets`
- **Description:** Get Grailed closets
- **Query Parameters:** `{ gdUserId, page? }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getVintedClosets`
- **Description:** Get Vinted closets
- **Query Parameters:** `{ vdUserId, page? }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getEtsyClosets`
- **Description:** Get Etsy closets
- **Query Parameters:** `{ etUserId, query?, sectionId?, offset? }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getShopifyClosets`  (Needs update)
- **Description:** Get Shopify closets
- **Query Parameters:** `{ userId, area }`
- **Response:** `{ success: boolean, data: { items: [] } }`

- **GET** `/getWhatnotItems`
- **Description:** Get Whatnot items
- **Query Parameters:** `{ wnUserId, query?, after? }`
- **Response:** `{ success: boolean, data: { items: [] } }`

---

## Update Listing Info (CL & PSK)

### Crosslisting (CL) - Update Inventory
- **POST** `/saveInventory`
- **Description:** Save inventory item
- **Body:** `{ userId, invenId, assetNames, primaryDetails, secondaryDetails, incompleteMarkets, status }`
  const { userId, invenId, primaryDetails, secondaryDetails, assetNames, incompleteMarkets, status} = req.body;
  const { title, description, brand, condition, primaryColor, secondaryColor, listingPrice, originPrice, soldPrice, currency} = primaryDetails;
  const { costPrice, sku, upc, rnNumber, tags, internalNotes, purchasePrice, itemHandlingCost, itemAdditionalCost, itemLocation, itemPurchaseDate } = secondaryDetails;
- **Response:** `{ success: boolean, data: { inventoryId } }`

- **POST** `/markInventoryAsSold`
- **Description:** Mark inventory as sold
- **Body:** `{ inventoryId, marketWithArea, soldPrice? }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/markInventoryAsActive`
- **Description:** Mark inventory as active
- **Body:** `{ inventoryId, soldPlatform }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/copyInventoryItem`
- **Description:** Copy inventory item
- **Body:** `{ inventoryId }`
- **Response:** `{ success: boolean, data: { newInventoryId } }`

- **DELETE** `/deleteInventory`
- **Description:** Delete inventory
- **Body:** `{ inventoryId }`
- **Response:** `{ success: boolean, message: string }`

### Market-Specific Updates
- **POST** `/savePoshmarkInventory`
- **Description:** Save Poshmark inventory
- **Body:** `{ userId, pmUserId, inventoryId, data: { itemDetails, categories, sizes, prices, additionalDetails }, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveMercariInventory`
- **Description:** Save Mercari inventory
- **Body:** `{ userId, inventoryId, data, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveDepopInventory`
- **Description:** Save Depop inventory
- **Body:** `{ userId, inventoryId, data, area, listedId? }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveEbayInventory`
- **Description:** Save eBay inventory
- **Body:** `{ userId, inventoryId, data, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveGrailedInventory`
- **Description:** Save Grailed inventory
- **Body:** `{ userId, inventoryId, data, area, listedId? }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveVintedInventory`
- **Description:** Save Vinted inventory
- **Body:** `{ userId, inventoryId, data, area, listedId? }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveEtsyInventory`
- **Description:** Save Etsy inventory
- **Body:** `{ userId, inventoryId, data, area, listedId? }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveShopifyInventory` (Not yet updated)
- **Description:** Save Shopify inventory
- **Body:** `{ userId, inventoryId, data, area, listedId? }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/saveWhatnotInventory`
- **Description:** Save Whatnot inventory
- **Body:** `{ userId, inventoryId, data, area, listedId? }`
- **Response:** `{ success: boolean, message: string }`

### Asset Management
- **POST** `/uploadAssetsToS3`
- **Description:** Upload assets to S3
- **Body:** `{ inventoryId, assetNames, file, generateThumb: true }`
- **Response:** `{ success: boolean, data: { assets: [] } }`
---

## Get Listing Performance

### Sales Analytics
- **GET** `/getSalesAnalytics`
- **Description:** Get sales analytics
- **Query Parameters:** `{ userId, curDate }`
- **Response:** `{ success: boolean, data: { connectedMarkets, monthlySales, recentSales } }`

- **GET** `/getSalesAnalyticsByPeriod`
- **Description:** Get sales analytics by period
- **Query Parameters:** `{ userId, period, curDate }`
- **Response:** `{ success: boolean, data: { sales: [] } }`

- **GET** `/getTodaySales`
- **Description:** Get today's sales
- **Query Parameters:** `{ userId }`
- **Response:** `{ success: boolean, data: { sales: [] } }`

### Statistics
- **GET** `/getStatistics`
- **Description:** Get general statistics
- **Query Parameters:** `{ userId, dateFrom, dateTo, prevDateFrom }`
- **Response:** `{ success: boolean, data: { stats } }`

- **GET** `/getAnalytics`
- **Description:** Get analytics
- **Query Parameters:** `{ userId, dateFrom, dateTo }`
- **Response:** `{ success: boolean, data: { analytics } }`

### Error Items
- **GET** `/getErrorItems`
- **Description:** Get error items
- **Query Parameters:** `{ userId }`
- **Response:** `{ success: boolean, data: { errors: [] } }`

### Market-Specific Performance (PSK)
- **GET** `/getTodayStats`
- **Description:** Get Poshmark today stats
- **Query Parameters:** `{ pmUserId, refreshSales }`
- **Response:** `{ success: boolean, data: { stats } }`

- **GET** `/getWeeklyStats`
- **Description:** Get Poshmark weekly stats
- **Query Parameters:** `{ pmUserId, refreshSales }`
- **Response:** `{ success: boolean, data: { stats } }`

- **GET** `/getMercariTodayStats`
- **Description:** Get Mercari today stats
- **Query Parameters:** `{  userId, mcrUserId, userTodayInUTC, needToUpdate }`
- **Response:** `{ success: boolean, data: { stats } }`

- **GET** `/getMercariWeeklyStats`
- **Description:** Get Mercari weekly stats
- **Query Parameters:** `{ mcrUserId }`
- **Response:** `{ success: boolean, data: { stats } }`

---

## Create/Edit Promotions or Offers (PSK)

### Failed Offers Management
- **GET** `/getFailedOffers`
- **Description:** Get failed offers
- **Query Parameters:** `{ pmUserId }`
- **Response:** `{ success: boolean, data: { results: [] } }`

- **POST** `/setReadFailedOffers`
- **Description:** Set read failed offers
- **Body:** `{ pmUserId }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/sendOffers`
- **Description:** Send offers
- **Body:** `{ pmUserId, listingId, discount, shippingDiscount }`
- **Response:** `{ success: boolean, data: string }`

- **POST** `/removeFailedOffer`
- **Description:** Remove failed offer
- **Body:** `{ listingId }`
- **Response:** `{ success: boolean, message: string }`

### OTL (Offer to Likers) Settings
- **GET** `/getMercariOTLSetting`
- **Description:** Get Mercari OTL setting
- **Query Parameters:** `{ userId }`
- **Response:** `{ success: boolean, data: { setting } }`

- **GET** `/getMercariOTLLogs`
- **Description:** Get Mercari OTL logs
- **Query Parameters:** `{ mcrUserId }`
- **Response:** `{ success: boolean, data: { logs: [] } }`

- **GET** `/getMercariIndividualOTL`
- **Description:** Get individual OTL
- **Query Parameters:** `{ userId, mcrUserId }`
- **Response:** `{ success: boolean, individuals: [] }`

- **DELETE** `/deleteMercariIndividualOTL`
- **Description:** Delete individual OTL
- **Body:** `{ userId, itemId }`
- **Response:** `{ success: boolean, message: string }`

### Bundle Offers
- **GET** `/getBundleOfferSettings`
- **Description:** Get bundle offer settings
- **Query Parameters:** `{ pmUserId }`
- **Response:** `{ success: boolean, data: { settings } }`

- **POST** `/updateBundleOffersToLikers`
- **Description:** Update bundle offers
- **Body:** `{ pmUserId, offersEnabled }`
- **Response:** `{ success: boolean, message: string }`

---

## Schedule an Auction (PSK)

### Auction Management
- **POST** `/auctionConfigs`
- **Description:** Create auction configuration
- **Body:** `{ pmShowId, covershot, poshmarkAccountId, title, duration, startAt, listings, price, priceType, alertTypes, alertTypeKeywords, shouldStartAutomatically, selectedListings,  pmUserId, hasEnded, isLiveShow, endedEarly}`
- **Response:** `{ success: boolean, data: { auctionId } }`

- **PATCH** `/auctionConfigs/{auctionId}`
- **Description:** Update auction
- **Body:** `{ pmUserId, title, duration, startDate, startTime, listings, price, priceType, alertTypes, alertTypeKeywords }`
- **Response:** `{ success: boolean, message: string }`

- **DELETE** `/auctionConfigs/{auctionId}`
- **Description:** Delete auction
- **Response:** `{ success: boolean, message: string }`

- **GET** `/auctionConfigs`
- **Description:** Get auction configurations
- **Query Parameters:** `{ userId, search, pmUserId }`
- **Response:** `{ success: boolean, data: { auctions: [] } }`

- **GET** `/auctionConfigs/{auctionId}`
- **Description:** Get specific auction
- **Response:** `{ success: boolean, data: { auction } }`

---

## Post/Cross-post a Listing (CL)

### Publishing to Markets
- **POST** `/publishOnPoshmark`
- **Description:** Publish on Poshmark
- **Body:** `{ assets, userId, pmUserId, inventoryId, xsrfToken, postId, postPayload, area, publishType  }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnMercari`
- **Description:** Publish on Mercari
- **Body:** `{ userId, assets, mcrUserId, inventoryId, postPayload, area, publishType }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnDepop`
- **Description:** Publish on Depop
- **Body:** `{ userId, depopUserId, assets, inventoryId, postPayload, area, publishType }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnEbay`
- **Description:** Publish on eBay
- **Body:** `{ userId, ebayUserId, inventoryId, assets, condition, conditionDescription, packageWeightAndSize, shippingLocation, product, categoryId, listingPolicies, format, listingDuration, pricingSummary, area }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnGrailed`
- **Description:** Publish on Grailed
- **Body:** `{ userId, gdUserId, postPayload, assets, inventoryId, area, publishType }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnVinted`
- **Description:** Publish on Vinted
- **Body:** `{ userId, vdUserId, postPayload, assets, inventoryId, area, publishType }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnEtsy`
- **Description:** Publish on Etsy
- **Body:** `{ userId, etUserId, postPayload, assets, inventoryId, area, publishType }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnShopify` (needs update)
- **Description:** Publish on Shopify
- **Body:** `{ userId, inventoryId, postPayload, area }`
- **Response:** `{ success: boolean, data: { listingId } }`

- **POST** `/publishOnWhatnot`
- **Description:** Publish on Whatnot
- **Body:** `{wnUserId, userId, assets, inventoryId, area, variables, sessionId, viewId}`
- **Response:** `{ success: boolean, data: { listingId } }`

### Delisting from Markets
- **POST** `/delistOnPoshmark`
- **Description:** Delist from Poshmark
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/delistOnMercari`
- **Description:** Delist from Mercari
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/delistOnDepop`
- **Description:** Delist from Depop
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **DELETE** `/delistOnEbay`
- **Description:** Delist from eBay
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/delistOnGrailed`
- **Description:** Delist from Grailed
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/delistOnVinted`
- **Description:** Delist from Vinted
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/delistOnEtsy`
- **Description:** Delist from Etsy
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/delistOnShopify`
- **Description:** Delist from Shopify
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

- **DELETE** `/delistOnWhatnot`
- **Description:** Delist from Whatnot
- **Body:** `{ inventoryId, area }`
- **Response:** `{ success: boolean, message: string }`

### Listing Scheduling
- **POST** `/saveListingSchedule`
- **Description:** Save listing schedule
- **Body:** `{ userId, inventoryId, timeToList, payload, availableMarket }`
- **Response:** `{ success: boolean, message: string }`

- **DELETE** `/removeListingSchedule`
- **Description:** Remove listing schedule
- **Body:** `{ inventoryId }`
- **Response:** `{ success: boolean, message: string }`

- **POST** `/updateTimeListingSchedule`
- **Description:** Update time listing schedule
- **Body:** `{ inventoryId, timeToList }`
- **Response:** `{ success: boolean, message: string }`

- **GET** `/getTimeListingScheduleRecords`
- **Description:** Get time listing schedule records
- **Query Parameters:** `{ userId }`
- **Response:** `{ success: boolean, data: { schedules: [] } }`

### Crosslisting Management
- **POST** `/addPublishLog`
- **Description:** Add publish log
- **Body:** `{ userId, inventoryId, title, s3Key, targetMarkets }`
- **Response:** `{ success: boolean, message: string }`

- **GET** `/getPublishLogs`
- **Description:** Get publish logs
- **Query Parameters:** `{ userId, offset, limit, filterValue, sortValue, searchValue, inventoryId }`
- **Response:** `{ success: boolean, data: { logs: [] } }`

- **POST** `/updatePublishLog`
- **Description:** Update publish log
- **Body:** `{ inventoryId, targetMarkets, successMarkets, failedMarkets }`
- **Response:** `{ success: boolean, message: string }`

- **GET** `/checkPublishAvailability`
- **Description:** Check publish availability
- **Query Parameters:** `{ userId, inventoryId, markets }`
- **Response:** `{ success: boolean, data: { available: boolean } }`

### Import and Export
- **POST** `/importUniversalItem`
- **Description:** Import universal item
- **Body:** `{ userId, item }`
`const {inventoryIds, listedMarkets:importMarkets, listedIds, title, description, existings} = item;`
- **Response:** `{ success: boolean, data: { item } }`

- **POST** `/saveImportedListing`
- **Description:** Save imported listing
- **Body:** `{ mode, userId, itemId, assets, primaryDetails, secondaryDetails, importFrom, data }`
- **Response:** `{ success: boolean, message: string }`

---

## Error Handling

### Common Error Responses
```javascript
// Authentication errors
{
  status: 401,
  message: "Please log in again."
}

// Validation errors
{
  status: 400,
  message: "Invalid parameters"
}

// Server errors
{
  status: 500,
  message: "An error occurred. Please try again."
}
```

### Token Refresh
The application automatically handles token refresh when a 401 error is received. The refresh flow:

1. Intercept 401 response
2. Use refresh token to get new access token
3. Retry original request with new token
4. If refresh fails, redirect to login

---

## Rate Limits and Timeouts

### Request Timeouts
- **Auth requests**: 180 seconds
- **Market login requests**: 180 seconds (3 minutes)
- **Scan all closets**: 300 seconds (5 minutes)
- **Regular API requests**: 120 seconds (2 minutes)
- **PSK requests**: 180 seconds

### Retry Logic
- Network errors trigger automatic retry
- 425 status codes trigger retry with exponential backoff
- Maximum retry attempts: 1 per request

---

## Authentication Headers

### Required Headers
```javascript
// For authenticated requests
{
  "authorization": "Bearer <accessToken>",
  "app_version": "<APP_VERSION>",
  "x-cl-user-id": "<userId>"
}

// For auth server requests
{
  "x-app-id": "com.ppt.poshsidekick",
  "x-source": "web"
}
```

---

## Platform-Specific Notes

### CL (Crosslisting)
- Manages inventory across multiple marketplaces
- Handles cross-posting and synchronization
- Provides unified analytics and reporting

### PSK (PoshSidekick)
- Specialized for Poshmark automation
- Offers advanced features like OTL, bundle offers, auctions
- Provides detailed Poshmark-specific analytics

### Market Support
- **Poshmark**: Full support (US, CA, UK)
- **Mercari**: Full support (US)
- **Depop**: Full support (US, UK)
- **eBay**: Full support (US)
- **Grailed**: Full support (US)
- **Vinted**: Full support (US)
- **Etsy**: Full support (US)
- **Shopify**: Full support
- **Whatnot**: Full support (US) 