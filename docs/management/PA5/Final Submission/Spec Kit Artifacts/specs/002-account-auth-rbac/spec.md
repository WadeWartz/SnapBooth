# Feature Specification: Account Authentication & Role-Based Access Control (SB-62)

**Feature Branch**: `[001-account-auth-rbac]`

**Created**: 2026-11-06

**Status**: Draft

**Input**: User description: "[SB-62] Backend Account Authentication and Role-Based Access Control (RBAC). Requirements: 1. Host & Admin Authentication: Host sign-up with email, password (min 8 chars, at least 1 number and 1 symbol), full_name, and terms consent; Host & Admin login via email and password using bcrypt hashing, issuing JWT access_token and refresh_token (with Remember Me extended expiration); Google OAuth 2.0 sign-in endpoint for 1-click Host onboarding; Password recovery: forgot-password endpoint generating a single-use, time-limited reset token, and reset-password endpoint to set a new password; Profile management: get current profile, update display name, avatar_url (Cloudinary URL only), contact info, and change password (requiring current password verification). 2. Ephemeral Guest Identity: Zero-registration guest session token issuance (JWT containing guest UUID, event_id, and nickname); Optional guest nickname input; auto-generate creative fallback nickname (e.g., 'Guest_842') if skipped, and allow updating nickname during active session. 3. Role-Based Access Control: FastAPI security dependencies to guard routes for Host, Admin, and Guest roles."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Host Account Registration & Credential Sign-In (Priority: P1)

Event organizers (Hosts) and platform Administrators need to securely register an account and sign in using their email and password so they can create and manage photobooth events, or govern the platform, with persistent or standard session durations.

**Why this priority**: Core identity creation and authentication for Hosts and Admins is the foundational prerequisite for all event creation, moderation, and administrative workflows in SnapBooth.

**Independent Test**: Can be fully tested by registering a new Host account with valid credentials, logging in to receive session credentials, and renewing an expired short-lived session token using a refresh token.

**Acceptance Scenarios**:

1. **Given** an unregistered visitor with a unique email, a password containing at least 8 characters (including at least 1 number and 1 symbol), a full name, and explicit terms consent, **When** they submit a registration request, **Then** a new active Host account is created and confirmed without exposing the password.
2. **Given** a registration request with an already-registered email, a weak password, or missing terms consent, **When** the request is submitted, **Then** the system rejects the registration with a clear validation error message.
3. **Given** a registered Host or Admin with valid credentials, **When** they sign in without "Remember Me", **Then** the system issues an active access credential and a standard-duration refresh credential.
4. **Given** a registered Host with valid credentials, **When** they sign in with "Remember Me" enabled, **Then** the system issues an extended-duration refresh credential so their session persists across browser restarts.
5. **Given** a user with a valid refresh credential, **When** their short-lived access credential expires and they request a token refresh, **Then** a new access credential is issued seamlessly.

---

### User Story 2 - Role-Based Access Control & Host Profile Management (Priority: P1)

Authenticated Hosts and Admins need their access restricted strictly to routes matching their assigned role, and Hosts need to view and update their personal profile details (display name, cloud-hosted avatar URL, contact info) and change their password securely.

**Why this priority**: Role isolation prevents unauthorized privilege escalation between Guests, Hosts, and Admins, while profile and password management allows Hosts to maintain their account security.

**Independent Test**: Can be tested by accessing Host-only, Admin-only, and Guest-only protected resources with each role's credentials to verify proper authorization enforcement, and by updating profile fields and changing the account password.

**Acceptance Scenarios**:

1. **Given** an authenticated user with a `Host` role, **When** they request their own profile or a Host-protected resource, **Then** access is granted and profile data is returned.
2. **Given** an authenticated `Host` or `Guest`, **When** they attempt to access an `Admin`-restricted resource, **Then** the system denies access with a forbidden authorization error.
3. **Given** an authenticated `Host`, **When** they update their display name, contact information, or avatar URL pointing to an approved cloud media host, **Then** their profile is updated and returned.
4. **Given** an authenticated `Host`, **When** they submit a profile avatar URL from an unapproved or local file path, **Then** the system rejects the update.
5. **Given** an authenticated `Host`, **When** they request a password change by providing their correct current password and a compliant new password, **Then** their password is updated and the old password is no longer accepted for sign-in.

---

### User Story 3 - Frictionless Ephemeral Guest Session Identity (Priority: P2)

Event attendees (Guests) need to join a photobooth session immediately without creating an account or password, receiving a temporary session identity scoped strictly to their target event, with an optional or auto-generated display nickname that they can update during the event.

**Why this priority**: Frictionless guest onboarding is a core value proposition of SnapBooth, ensuring guests can start taking photos within seconds of scanning an event code.

**Independent Test**: Can be tested independently by requesting a guest session for a target event ID (both with and without a custom nickname), verifying the issued temporary session identity contains the guest's unique identifier, event scope, and nickname, and updating the nickname mid-session.

**Acceptance Scenarios**:

1. **Given** a guest joining an event without providing a nickname, **When** a guest session is requested for that event, **Then** the system generates a unique guest identifier, assigns a randomized creative fallback nickname (e.g., `Guest_842` or `HappySnapper_19`), and issues a temporary guest session token scoped to that event.
2. **Given** a guest joining an event with a custom nickname (e.g., "Minh"), **When** a guest session is requested, **Then** the issued guest session token records "Minh" as their display nickname for that event.
3. **Given** an active guest with a valid guest session token, **When** they update their nickname during the session, **Then** the system returns an updated guest session state reflecting the new nickname while preserving their unique guest identifier and event scope.
4. **Given** a guest with a session token scoped to Event A, **When** they attempt to access resources belonging to Event B or Host management functions, **Then** access is denied.

---

### User Story 4 - Password Recovery & 1-Click Social Onboarding (Priority: P3)

Hosts who forget their password need a self-service recovery flow using a single-use, time-limited reset token, and new or returning Hosts need the ability to sign in with 1 click using their Google account.

**Why this priority**: Reduces onboarding friction for Hosts and prevents permanent account lockout when passwords are forgotten.

**Independent Test**: Can be tested by triggering a forgot-password request, consuming the single-use reset token to set a new password, verifying the token cannot be reused, and exchanging a valid Google identity token for a SnapBooth Host session.

**Acceptance Scenarios**:

1. **Given** a registered Host email, **When** a forgot-password request is submitted, **Then** a single-use, time-limited reset token is generated and a neutral confirmation message is returned (preventing email enumeration).
2. **Given** a valid, unexpired password reset token and a compliant new password, **When** the reset-password request is submitted, **Then** the account password is updated and the reset token is immediately invalidated against future use.
3. **Given** an expired or already-used password reset token, **When** a reset-password request is submitted, **Then** the system rejects the request with an invalid/expired token error.
4. **Given** a user authenticating with a valid Google account identity, **When** they submit the social sign-in request, **Then** the system either links to their existing Host account (by verified email) or provisions a new Host account and issues standard session credentials.

---

### Edge Cases

- **Email Case-Sensitivity & Whitespace**: Registration and login requests with mixed-case or leading/trailing spaces in email addresses (e.g., `  Host@Example.com `) MUST be normalized to lowercase trimmed strings before lookup or storage to prevent duplicate accounts.
- **Account Enumeration Protection**: Forgot-password requests for non-existent email addresses MUST return the same success message and response structure as registered emails so attackers cannot probe registered accounts.
- **Suspended/Inactive Accounts**: If an Administrator has deactivated or suspended a Host account (`is_active = false`), login, token refresh, and protected route requests MUST be rejected immediately even if the password or token signature is valid.
- **OAuth Account without Password**: A Host who registered exclusively via Google Sign-In and has no local password set MUST receive a clear guidance message if they attempt standard email/password login or password change without first setting a password via recovery.
- **Avatar Cloud URL Enforcement**: Profile updates MUST validate that `avatar_url` is a valid HTTPS URL hosted on the designated cloud media domain (`res.cloudinary.com`) and reject raw binary uploads or arbitrary external/local paths.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST allow new Hosts to register with a unique email address, full name, password, and explicit acceptance of Terms of Service and Privacy Policy (`terms_accepted = true`).
- **FR-002**: System MUST enforce password complexity rules across registration, password change, and password reset: minimum 8 characters, containing at least one numeric digit (`0-9`) and at least one special symbol.
- **FR-003**: System MUST store account passwords exclusively using salted one-way cryptographic hashing and MUST NEVER return password hashes in any response.
- **FR-004**: System MUST authenticate Hosts and Admins via email and password, issuing both a short-lived access token and a refresh token.
- **FR-005**: System MUST support a `remember_me` flag during login that extends the refresh token lifetime from the standard duration (7 days) to an extended duration (30 days).
- **FR-006**: System MUST provide a token refresh capability that validates an active refresh token and issues a fresh access token without requiring the user to re-enter credentials.
- **FR-007**: System MUST support 1-click Host sign-in via Google OAuth 2.0 identity verification, automatically creating an active Host profile on first login or authenticating the existing Host profile matching the verified email.
- **FR-008**: System MUST provide a password recovery initiation workflow that generates a single-use, time-limited reset token (valid for 15 minutes) associated with the user's account.
- **FR-009**: System MUST provide a password reset completion workflow that verifies the reset token is valid, unexpired, and unused, updates the user's password hash, and marks the token as consumed.
- **FR-010**: System MUST allow authenticated Hosts and Admins to retrieve their current profile and update their `full_name`, `contact_info`, and `avatar_url` (restricted to valid Cloudinary HTTPS URLs).
- **FR-011**: System MUST allow authenticated Hosts and Admins to change their password by verifying their `current_password` before applying the `new_password`.
- **FR-012**: System MUST issue ephemeral Guest session tokens without requiring account registration, embedding a unique guest session UUID, the target `event_id`, the `guest` role, and a display `nickname`.
- **FR-013**: System MUST assign a randomized creative fallback nickname (e.g., `Guest_842`) whenever a guest joins without specifying a custom nickname, and allow the guest to update their nickname during an active session.
- **FR-014**: System MUST provide reusable role-based authorization guards that enforce route access for `host`, `admin`, and `guest` roles and return standardized error responses (`401 Unauthorized` for missing/invalid tokens, `403 Forbidden` for insufficient role permissions).

### Key Entities

- **User**: Persistent account representing a `Host` or `Admin`. Key attributes: unique identifier (`id`), normalized `email`, `hashed_password` (nullable for OAuth-only users), `full_name`, `avatar_url` (Cloudinary URL), `contact_info`, `role` (`host` or `admin`), `oauth_provider` (`local` or `google`), `oauth_sub`, `terms_accepted_at`, `is_active`, `created_at`, `updated_at`.
- **PasswordResetToken**: Single-use recovery record linked to a `User`. Key attributes: unique identifier (`id`), `user_id`, cryptographic `token_hash`, `expires_at`, `used_at` (nullable), `created_at`.
- **GuestIdentity (Ephemeral Claim Set)**: Stateless or session-scoped guest identity represented in the guest's session credential. Key attributes: `guest_id` (UUID), `event_id` (scoped target event), `nickname` (custom or generated fallback), `role` (`guest`), `issued_at`, `expires_at`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: New Hosts can complete account registration or Google 1-click sign-in and reach an authenticated state in under 30 seconds.
- **SC-002**: 95% of authentication, token validation, and profile management requests complete within under 1 second under normal operating conditions.
- **SC-003**: Event guests can obtain a valid ephemeral guest identity and nickname in a single step without providing an email address or password.
- **SC-004**: 100% of unauthorized requests (expired tokens, tampered signatures, or cross-role access attempts such as a Guest calling a Host or Admin endpoint) are blocked with appropriate authorization errors and zero sensitive data leakage.
- **SC-005**: 100% of consumed or expired password reset tokens are rejected upon replay attempts.

## Assumptions

- **Token Lifetimes**: By default, short-lived access tokens expire in 30 minutes; standard refresh tokens expire in 7 days; "Remember Me" refresh tokens expire in 30 days; ephemeral Guest session tokens expire in 24 hours (covering a full single-day event); password reset tokens expire in 15 minutes.
- **Admin Provisioning**: Public registration exclusively creates `host` accounts. `admin` accounts are provisioned via database seeding or administrative promotion, never through the public sign-up endpoint.
- **Password Reset Delivery in Development**: Because external transactional email infrastructure is outside the core semester scope, the system will support a configurable delivery adapter that logs the reset token/link in development/testing environments while keeping the production response enumeration-safe.
- **Avatar Hosting**: User avatar binary uploads are handled via the platform's Cloudinary media workflow; the profile update endpoint accepts and validates the resulting `https://res.cloudinary.com/...` URL in compliance with the Zero Local File Storage Policy.
