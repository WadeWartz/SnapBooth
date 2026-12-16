# Phase 1 API Contracts: Account Authentication & RBAC (SB-62)

**Base Path**: `/api/v1`  
**Content-Type**: `application/json`  
**Standard Response Envelope** (Constitution Section 4.1 Rule 5):
```json
{
  "success": true,
  "data": {},
  "message": "Operation completed successfully"
}
```
**Standard Error Envelope**:
```json
{
  "success": false,
  "data": null,
  "message": "Human-readable error description"
}
```

---

## 1. Host & Admin Authentication Endpoints (`/api/v1/auth`)

### 1.1 Register Host Account
- **Endpoint**: `POST /api/v1/auth/register`
- **Access**: Public
- **Request Body**:
  ```json
  {
    "email": "host@example.com",
    "password": "StrongPassword!123",
    "full_name": "Phạm Nguyễn Thanh Tùng",
    "contact_info": "0901234567",
    "terms_accepted": true
  }
  ```
- **Responses**:
  - `201 Created`: Returns newly created `UserRead` profile + `access_token` and `refresh_token`.
  - `400 Bad Request`: Email already registered or `terms_accepted` is `false`.
  - `422 Unprocessable Entity`: Invalid email format or password fails complexity rules (min 8 chars, 1 number, 1 symbol).

---

### 1.2 Host & Admin Login
- **Endpoint**: `POST /api/v1/auth/login`
- **Access**: Public
- **Request Body**:
  ```json
  {
    "email": "host@example.com",
    "password": "StrongPassword!123",
    "remember_me": true
  }
  ```
- **Success Response (`200 OK`)**:
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJhbGci...",
      "refresh_token": "eyJhbGci...",
      "token_type": "bearer",
      "expires_in": 1800,
      "user": {
        "id": "b3d7a8e0-...",
        "email": "host@example.com",
        "full_name": "Phạm Nguyễn Thanh Tùng",
        "avatar_url": null,
        "contact_info": "0901234567",
        "role": "host",
        "is_active": true
      }
    },
    "message": "Login successful"
  }
  ```
- **Error Responses**:
  - `401 Unauthorized`: Invalid email or password.
  - `403 Forbidden`: Account is suspended (`is_active == false`).

---

### 1.3 Refresh Access Token
- **Endpoint**: `POST /api/v1/auth/refresh`
- **Access**: Public (requires valid `refresh_token` in body)
- **Request Body**:
  ```json
  {
    "refresh_token": "eyJhbGci..."
  }
  ```
- **Success Response (`200 OK`)**: Returns a new `access_token` (and `expires_in: 1800`).
- **Error Responses**:
  - `401 Unauthorized`: Invalid, expired, or non-refresh token type.
  - `403 Forbidden`: User account has been deactivated.

---

### 1.4 Google OAuth 2.0 Sign-In
- **Endpoint**: `POST /api/v1/auth/google`
- **Access**: Public
- **Request Body**:
  ```json
  {
    "id_token": "google-oauth-id-token",
    "remember_me": false
  }
  ```
- **Success Response (`200 OK`)**: Returns `access_token`, `refresh_token`, `token_type`, and `user` profile (automatically creating a `host` account if signing in for the first time).
- **Error Responses**:
  - `401 Unauthorized`: Invalid or unverified Google token.
  - `403 Forbidden`: Account is deactivated.

---

### 1.5 Forgot Password (Request Reset Token)
- **Endpoint**: `POST /api/v1/auth/forgot-password`
- **Access**: Public
- **Request Body**:
  ```json
  {
    "email": "host@example.com"
  }
  ```
- **Success Response (`200 OK`)**: Always returns `200 OK` with an enumeration-safe message (`"If that email is registered, a password reset link has been generated."`). In development/testing mode (`APP_ENV != "production"`), `data.dev_reset_token` is included to enable automated testing without an external SMTP server.

---

### 1.6 Reset Password (Consume Reset Token)
- **Endpoint**: `POST /api/v1/auth/reset-password`
- **Access**: Public
- **Request Body**:
  ```json
  {
    "token": "raw-url-safe-reset-token",
    "new_password": "NewStrongPassword!456",
    "confirm_password": "NewStrongPassword!456"
  }
  ```
- **Responses**:
  - `200 OK`: Password updated and token marked consumed.
  - `400 Bad Request`: Token invalid, expired (>15 mins), or already used; or `new_password != confirm_password`.
  - `422 Unprocessable Entity`: `new_password` fails password complexity rules.

---

## 2. Ephemeral Guest Identity Endpoints (`/api/v1/auth/guest`)

### 2.1 Issue Guest Session Token
- **Endpoint**: `POST /api/v1/auth/guest`
- **Access**: Public
- **Request Body**:
  ```json
  {
    "event_id": "event-uuid-or-code",
    "nickname": "Minh"
  }
  ```
  *(Note: `nickname` is optional. If omitted or blank, backend generates a fallback such as `"Guest_842"`.)*
- **Success Response (`201 Created`)**:
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJhbGci...",
      "token_type": "bearer",
      "guest": {
        "guest_id": "9f1c2d3e-...",
        "event_id": "event-uuid-or-code",
        "nickname": "Minh",
        "role": "guest"
      }
    },
    "message": "Guest session initialized"
  }
  ```

---

### 2.2 Update Guest Nickname During Active Session
- **Endpoint**: `PATCH /api/v1/auth/guest/nickname`
- **Access**: Protected (`Bearer <guest_token>`, Role: `guest`)
- **Request Body**:
  ```json
  {
    "nickname": "HappySnapper_99"
  }
  ```
- **Success Response (`200 OK`)**: Issues an updated guest `access_token` preserving the original `guest_id` and `event_id` with the updated `nickname`.

---

## 3. Profile Management & RBAC Verification Endpoints (`/api/v1/users`)

### 3.1 Get Current Authenticated Profile
- **Endpoint**: `GET /api/v1/users/me`
- **Access**: Protected (`Bearer <access_token>`, Role: `host` or `admin`)
- **Success Response (`200 OK`)**: Returns current user's `UserRead` object.

---

### 3.2 Update Host/Admin Profile
- **Endpoint**: `PATCH /api/v1/users/me`
- **Access**: Protected (`Bearer <access_token>`, Role: `host` or `admin`)
- **Request Body** (all fields optional):
  ```json
  {
    "full_name": "Tùng Phạm",
    "avatar_url": "https://res.cloudinary.com/snapbooth/image/upload/v1/avatars/user1.png",
    "contact_info": "0987654321"
  }
  ```
- **Responses**:
  - `200 OK`: Returns updated `UserRead` profile.
  - `422 Unprocessable Entity`: `avatar_url` does not start with `https://res.cloudinary.com/`.

---

### 3.3 Change Password
- **Endpoint**: `POST /api/v1/users/me/change-password`
- **Access**: Protected (`Bearer <access_token>`, Role: `host` or `admin`)
- **Request Body**:
  ```json
  {
    "current_password": "StrongPassword!123",
    "new_password": "UpdatedPassword#789",
    "confirm_password": "UpdatedPassword#789"
  }
  ```
- **Responses**:
  - `200 OK`: Password updated.
  - `400 Bad Request`: Incorrect `current_password` or passwords do not match.
  - `422 Unprocessable Entity`: `new_password` fails complexity validation.

---

### 3.4 Admin Governance Verification Route
- **Endpoint**: `GET /api/v1/users/admin-check`
- **Access**: Protected (`Bearer <access_token>`, Role: `admin` only)
- **Responses**:
  - `200 OK`: Confirms admin role access.
  - `403 Forbidden`: Returned when accessed by a `host` or `guest` token.
