# Phase 0 Research: Account Authentication & Role-Based Access Control (SB-62)

**Feature**: `001-account-auth-rbac`  
**Date**: 2026-11-06  
**Status**: Completed (All technical unknowns resolved)

---

## 1. Password Hashing & Complexity Enforcement

- **Decision**: Use `passlib[bcrypt]` (with `bcrypt` backend) for salted one-way password hashing and Pydantic v2 field validators (`@field_validator`) on request schemas to enforce complexity rules (minimum 8 characters, at least 1 digit `[0-9]`, and at least 1 special character `[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\;'/`~]`).
- **Rationale**: Mandated by Project Constitution Section 2.2 (`passlib[bcrypt]`) and NFR-SEC-02. Validating complexity at the Pydantic schema layer rejects weak passwords with a `422 Unprocessable Entity` before touching database sessions or hashing CPU cycles.
- **Alternatives Considered**:
  - `argon2-cffi`: Strong modern alternative, but `passlib[bcrypt]` is explicitly required by the SnapBooth constitution.
  - Database-level check constraints for password complexity: Impossible because the database only receives the irreversible bcrypt hash.

---

## 2. Stateless JWT Architecture & Multi-Role Claims (`Host`, `Admin`, `Guest`)

- **Decision**: Use `python-jose[cryptography]` with `HS256` signing (`SECRET_KEY` loaded via `pydantic-settings`) to issue three distinct token types distinguished by a `"type"` claim (`"access"`, `"refresh"`, `"guest"`) and a `"role"` claim (`"host"`, `"admin"`, `"guest"`):
  - **Access Token (`type: "access"`)**: Expires in 30 minutes (`ACCESS_TOKEN_EXPIRE_MINUTES = 30`). Claims: `sub` (User UUID), `role` (`host` | `admin`), `type: "access"`, `iat`, `exp`.
  - **Refresh Token (`type: "refresh"`)**: Expires in 7 days by default (`REFRESH_TOKEN_EXPIRE_DAYS = 7`) or 30 days when `remember_me=True` (`REMEMBER_ME_EXPIRE_DAYS = 30`). Claims: `sub` (User UUID), `role` (`host` | `admin`), `type: "refresh"`, `iat`, `exp`.
  - **Guest Ephemeral Token (`type: "guest"`)**: Expires in 24 hours (`GUEST_TOKEN_EXPIRE_HOURS = 24`). Claims: `sub` (Generated Guest UUID), `role: "guest"`, `type: "guest"`, `event_id` (Scoped Event UUID/code), `nickname` (Display name), `iat`, `exp`.
- **Rationale**: Directly satisfies Constitution Section 1 (Principle 3: Frictionless Guest Experience), Section 2.2 (`python-jose[cryptography]`), and PA2 Vision Document Section 2.4 (Ephemeral Guest Mode without persistent user rows). Including `"type"` in the JWT payload prevents an attacker from using a `refresh` token directly as a bearer `access` token on protected API routes.
- **Alternatives Considered**:
  - Stateful Redis session store: Introduces extra infrastructure outside the free-tier stack defined in the constitution.
  - Storing anonymous Guests in the `users` table: Violates the ephemeral guest assumption in PA2 and pollutes the `users` table with thousands of disposable rows.

---

## 3. Single-Use, Time-Limited Password Reset Tokens

- **Decision**: Generate a cryptographically secure URL-safe token using `secrets.token_urlsafe(32)`, store only its **SHA-256 hash** (`hashlib.sha256`) in a `password_reset_tokens` table with `expires_at = now() + 15 minutes` and `used_at = None`. When the user submits the token to `/api/v1/auth/reset-password`, hash the incoming token, verify `used_at IS NULL` and `expires_at > now()`, update the user's password, and set `used_at = now()` in the same transaction.
- **Rationale**: Storing a fast SHA-256 digest of a high-entropy random token prevents plaintext token leakage if the database is inspected, while `used_at` guarantees strict single-use semantics (SC-005).
- **Alternatives Considered**:
  - Stateless JWT reset token: Harder to invalidate strictly after a single use if the user clicks the reset link twice within the 15-minute window unless tracked or coupled with the user's current `hashed_password` state.

---

## 4. Google OAuth 2.0 Sign-In Verification

- **Decision**: Expose `POST /api/v1/auth/google` accepting an `id_token` (or access token) from Google Sign-In. Verify the token asynchronously via Google's token verification endpoint (`https://oauth2.googleapis.com/tokeninfo`) using `httpx.AsyncClient` (already in the constitution stack) and validate that `aud` matches `GOOGLE_CLIENT_ID` and `email_verified` is true. Upsert the `User` by normalized email (`oauth_provider="google"`, `oauth_sub=sub`) and return standard SnapBooth `access_token` and `refresh_token`.
- **Rationale**: Uses `httpx` (already mandated by the constitution) without heavy synchronous third-party OAuth client libraries that block the ASGI event loop (Constitution Section 4.1 Rule 2: Asynchronous Execution).
- **Alternatives Considered**:
  - Synchronous `requests` call: Violates Constitution Section 4.1 Rule 2 (`async def` / `await` mandatory for external network calls).

---

## 5. FastAPI RBAC Dependency Injection & Uniform Response Envelope

- **Decision**:
  - Implement reusable FastAPI dependencies in `app/core/deps.py`:
    - `get_current_principal`: Decodes Bearer JWT and returns either a `User` ORM instance (for `host`/`admin`, verifying `is_active == True`) or a `GuestPrincipal` schema (for `guest`).
    - `require_host`: Allows active `host` (or `admin`) users.
    - `require_admin`: Allows active `admin` users only (`403 Forbidden` otherwise).
    - `require_guest`: Allows valid `guest` tokens and verifies `event_id` scope.
  - Implement a generic Pydantic wrapper `ApiResponse[T]` (`{"success": bool, "data": Optional[T], "message": str}`) and custom FastAPI exception handlers so both happy-path responses and `HTTPException` / `RequestValidationError` responses conform to Constitution Section 4.1 Rule 5 & Rule 6.
- **Rationale**: Centralizes RBAC logic and response formatting so downstream features (`SB-63` Event Management, `SB-64` Asset Management) can protect endpoints with a single `Depends(require_host)`.
