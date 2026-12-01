# API Contract: Camera Capture & Photo Persistence

**Prefix**: `/api/v1/photos`  
**Tags**: `Photos`  
**Content-Type**: `application/json`

---

## 1. Create & Persist Photo Capture

Save a newly captured photo to the database for an active event.

- **Method**: `POST`
- **Path**: `/api/v1/photos`
- **Authentication**: Optional (Guest or Host)
- **Status Code**: `201 Created`

### Request Body
```json
{
  "event_code": "DEMO2026",
  "uploader_name": "Minh Hoàng",
  "image_data": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
  "layout_type": "single"
}
```

### Response (201 Created)
```json
{
  "success": true,
  "data": {
    "id": "e7b1a2c3-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
    "event_id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "public_id": "photo_e7b1a2c3",
    "uploader_name": "Minh Hoàng",
    "image_url": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
    "thumbnail_url": "data:image/jpeg;base64,/9j/4AAQSkZJRg...",
    "layout_type": "single",
    "status": "approved",
    "is_favorite": false,
    "created_at": "2026-11-18T14:30:00Z"
  },
  "message": "Photo captured and saved to event album successfully"
}
```

---

## 2. List Event Photos

Retrieve all active photos belonging to a specific event.

- **Method**: `GET`
- **Path**: `/api/v1/photos/event/{event_id_or_code}`
- **Authentication**: Public
- **Status Code**: `200 OK`

### Response (200 OK)
```json
{
  "success": true,
  "data": [
    {
      "id": "e7b1a2c3-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
      "event_id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
      "public_id": "photo_e7b1a2c3",
      "uploader_name": "Minh Hoàng",
      "image_url": "data:image/jpeg;base64,...",
      "thumbnail_url": "data:image/jpeg;base64,...",
      "layout_type": "single",
      "status": "approved",
      "is_favorite": false,
      "created_at": "2026-11-18T14:30:00Z"
    }
  ],
  "message": "Event photos retrieved successfully"
}
```
