# Quickstart & Validation Guide: Account Authentication & RBAC (SB-62)

**Feature**: `001-account-auth-rbac`  
**Target Directory**: `src/backend/`  
**API Contract**: [contracts/auth-api.md](file:///C:/Users/phtun/SnapBooth/specs/001-account-auth-rbac/contracts/auth-api.md)  
**Data Model**: [data-model.md](file:///C:/Users/phtun/SnapBooth/specs/001-account-auth-rbac/data-model.md)

---

## 1. Prerequisites & Environment Setup

1. **Python Version**: Python 3.10+
2. **Install Dependencies**:
   ```powershell
   cd src/backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. **Environment Configuration (`src/backend/.env`)**:
   Copy `src/backend/.env.example` to `src/backend/.env`:
   ```ini
   APP_ENV=development
   SECRET_KEY=super-secret-development-jwt-key-change-in-prod
   DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/snapbooth
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   REFRESH_TOKEN_EXPIRE_DAYS=7
   REMEMBER_ME_EXPIRE_DAYS=30
   GUEST_TOKEN_EXPIRE_HOURS=24
   GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
   ```

---

## 2. Database Migration & Server Startup

1. **Run Alembic Migrations**:
   ```powershell
   cd src/backend
   alembic upgrade head
   ```
2. **Start the FastAPI Development Server**:
   ```powershell
   uvicorn main:app --reload --port 8000
   ```
3. **Open Interactive API Docs**:
   Navigate to `http://localhost:8000/docs` in your browser.

---

## 3. Automated Test Execution

Run the full contract and integration test suite via `pytest`:

```powershell
cd src/backend
pytest -v
```

### Key Validation Scenarios Verified by Tests:
1. **Host Registration & Login (`US1`)**:
   - Registers a Host at `POST /api/v1/auth/register` and verifies weak passwords or missing `terms_accepted` fail with `422`/`400`.
   - Logs in at `POST /api/v1/auth/login` (with `remember_me=false` and `remember_me=true`) and exchanges the refresh token at `POST /api/v1/auth/refresh`.
2. **RBAC & Profile Management (`US2`)**:
   - Calls `GET /api/v1/users/me` and `PATCH /api/v1/users/me` with a valid Cloudinary `avatar_url`.
   - Rejects non-Cloudinary `avatar_url` values with `422`.
   - Verifies a `Host` or `Guest` calling `GET /api/v1/users/admin-check` receives `403 Forbidden`, while an `Admin` receives `200 OK`.
3. **Ephemeral Guest Identity (`US3`)**:
   - Calls `POST /api/v1/auth/guest` without a nickname and verifies a fallback nickname (`Guest_XXX`) and event-scoped JWT are returned.
   - Calls `PATCH /api/v1/auth/guest/nickname` with the guest token to update the nickname mid-session.
4. **Password Recovery & Single-Use Token Enforcement (`US4`)**:
   - Calls `POST /api/v1/auth/forgot-password` and uses the issued token at `POST /api/v1/auth/reset-password`.
   - Replays the same reset token a second time and confirms it is rejected with `400 Bad Request`.
