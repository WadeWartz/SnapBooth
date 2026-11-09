# Phase 1 Data Model: Account Authentication & Role-Based Access Control (SB-62)

**Feature**: `001-account-auth-rbac`  
**Database**: PostgreSQL + SQLAlchemy 2.0 (`AsyncSession` via `asyncpg`)  
**Migrations**: Alembic (`src/backend/alembic/`)

---

## 1. Relational Entities

```mermaid
erDiagram
    USERS ||--o{ PASSWORD_RESET_TOKENS : "requests recovery"

    USERS {
        uuid id PK
        varchar(255) email UK "Lowercase trimmed, indexed"
        varchar(255) hashed_password "Nullable for Google OAuth-only users"
        varchar(120) full_name "Not null"
        varchar(512) avatar_url "Nullable, must be https://res.cloudinary.com/..."
        varchar(255) contact_info "Nullable phone or secondary contact"
        varchar(20) role "Enum: host | admin (default: host)"
        varchar(30) oauth_provider "Enum: local | google (default: local)"
        varchar(255) oauth_sub "Nullable Google subject ID"
        timestamptz terms_accepted_at "Not null for registered hosts"
        boolean is_active "Default: true"
        timestamptz created_at "Default: now()"
        timestamptz updated_at "Auto-updated on modification"
    }

    PASSWORD_RESET_TOKENS {
        uuid id PK
        uuid user_id FK "References users.id ON DELETE CASCADE"
        varchar(64) token_hash UK "SHA-256 hex digest of reset token"
        timestamptz expires_at "15 minutes from creation"
        timestamptz used_at "Nullable; set when consumed"
        timestamptz created_at "Default: now()"
    }
```

---

## 2. Table Specifications & Validation Rules

### 2.1 `users` Table (`app/models/user.py`)

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY`, default `uuid4` | Unique account identifier |
| `email` | `String(255)` | `UNIQUE`, `NOT NULL`, `INDEX` | Normalized (`strip().lower()`) email address |
| `hashed_password` | `String(255)` | `NULLABLE` | Salted bcrypt hash (`NULL` only if `oauth_provider == 'google'` and no password set) |
| `full_name` | `String(120)` | `NOT NULL` | Display name of the Host or Admin |
| `avatar_url` | `String(512)` | `NULLABLE` | Must start with `https://res.cloudinary.com/` if provided (Zero Local File Storage Policy) |
| `contact_info` | `String(255)` | `NULLABLE` | Optional contact phone or organization info |
| `role` | `String(20)` | `NOT NULL`, default `'host'` | Allowed values: `'host'`, `'admin'` |
| `oauth_provider` | `String(30)` | `NOT NULL`, default `'local'` | Allowed values: `'local'`, `'google'` |
| `oauth_sub` | `String(255)` | `NULLABLE`, `INDEX` | External OAuth provider subject identifier |
| `terms_accepted_at` | `DateTime(timezone=True)` | `NOT NULL` | Timestamp when user accepted Terms & Privacy Policy |
| `is_active` | `Boolean` | `NOT NULL`, default `True` | Account status; `False` blocks login and token usage immediately |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, server default `now()` | Record creation timestamp |
| `updated_at` | `DateTime(timezone=True)` | `NOT NULL`, server default `now()`, `onupdate=now()` | Last modification timestamp |

#### Domain Validation Rules:
- **Email Normalization**: Always converted via `email.strip().lower()` prior to database query or insert.
- **Password Complexity** (validated on plaintext input before hashing):
  - Length: `8 <= len(password) <= 128`
  - Contains at least one digit `\d`
  - Contains at least one special character `[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\;'/`~]`
- **Terms Consent**: Registration payload must contain `terms_accepted: true`, which sets `terms_accepted_at = datetime.now(timezone.utc)`.
- **Cloudinary Avatar Constraint**: If `avatar_url` is non-null, it must match `^https://res\.cloudinary\.com/.+`.

---

### 2.2 `password_reset_tokens` Table (`app/models/password_reset.py`)

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY`, default `uuid4` | Unique token record ID |
| `user_id` | `UUID` | `FOREIGN KEY (users.id) ON DELETE CASCADE`, `INDEX` | Owning user account |
| `token_hash` | `String(64)` | `UNIQUE`, `NOT NULL`, `INDEX` | SHA-256 hex digest of raw URL-safe reset token |
| `expires_at` | `DateTime(timezone=True)` | `NOT NULL` | Expiration timestamp (`created_at + 15 minutes`) |
| `used_at` | `DateTime(timezone=True)` | `NULLABLE` | Timestamp when token was consumed (`NULL` = unused) |
| `created_at` | `DateTime(timezone=True)` | `NOT NULL`, server default `now()` | Creation timestamp |

#### State Transitions for `PasswordResetToken`:
1. **Issued (`used_at IS NULL` and `expires_at > now()`)**: Token is active and can be used once.
2. **Consumed (`used_at IS NOT NULL`)**: Terminal state after successful password reset; subsequent attempts fail with `400 Bad Request`.
3. **Expired (`used_at IS NULL` and `expires_at <= now()`)**: Terminal state after 15 minutes; subsequent attempts fail with `400 Bad Request`.

---

## 3. Ephemeral Entity (Stateless JWT Claim Model)

### 3.1 `GuestSessionPrincipal` (`app/schemas/auth.py`)
Per the PA2 Vision Document and Project Constitution (Frictionless Guest Experience), guests do not require account registration in `users`. Their session state is encoded in a signed JWT:

| Claim / Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `sub` (`guest_id`) | `UUID (str)` | Required | Unique ephemeral guest session UUID |
| `role` | `Literal["guest"]` | Always `"guest"` | Enforces guest role isolation |
| `type` | `Literal["guest"]` | Always `"guest"` | Distinguishes from Host access/refresh tokens |
| `event_id` | `str` | Required, non-empty | Scopes the guest strictly to a single event |
| `nickname` | `str` | 1–50 chars | Custom nickname or auto-generated fallback (e.g., `"Guest_842"`, `"HappySnapper_19"`) |
| `iat` | `int` | Unix timestamp | Issued-at timestamp |
| `exp` | `int` | Unix timestamp | Expiration timestamp (`iat + 24 hours`) |
