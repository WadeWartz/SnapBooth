# SnapBooth - Project Constitution

This document defines the core principles, technical standards, architecture, and engineering guidelines for the **SnapBooth** project. All team members and AI coding assistants must strictly adhere to these rules across all sprints.

---

## 1. Core Principles

1. **Security & Secrets Governance:** Never commit API keys, secrets, database credentials, or `.env` files to the repository. All environment variables must be managed via `.env` and loaded using `pydantic-settings` on the backend and Vite environment variables (`import.meta.env`) on the frontend.
2. **Zero Local File Storage Policy:** The application server and database must NEVER save uploaded photos or asset graphics to the local disk or database blobs. All user photos, custom frames, and stickers MUST be uploaded to **Cloudinary**, and only the returned secure URLs and metadata are stored in PostgreSQL.
3. **Frictionless Guest Experience:** Event attendees must be able to join an event, capture photos, and contribute to the album within seconds via a QR code or short event code, without mandatory account registration or app downloads.
4. **Responsive In-Browser Photobooth:** Camera capture, burst mode, and canvas editing must run smoothly and with low latency on mobile, tablet, and desktop web browsers. Camera operations and canvas rendering are executed 100% client-side.
5. **Real-Time Live Interaction:** Photos submitted to an event must be broadcast immediately to the Host's Live Photo Wall via WebSockets without requiring page reloads.
6. **Cost-Effective, Purposeful AI:** The AI Concept Advisor is strictly an intent-driven assistant using **single-shot extraction** via the Groq API (Llama 3, returning strict JSON). Multi-turn chat is forbidden; asset querying, scoring, and ranking must be handled natively by our backend and database.
7. **Specification-Driven Rigor:** Spec Kit must drive feature development from specifications down to tasks, code implementation, and testing.

---

## 2. Technical Stack & Architecture

### 2.1 Frontend Stack
- **Framework & Build:** React 18+ with Vite and TypeScript.
- **Routing & Guards:** `react-router-dom` with role-based route guards for `Host`, `Guest`, and `Admin`.
- **UI & Styling:** TailwindCSS + `shadcn/ui` (Radix UI primitives).
- **Icons & Animations:** `lucide-react` for iconography; `motion` (Framer Motion) for step transitions; `canvas-confetti` for celebratory effects on the Live Wall.
- **Data Fetching & State:**
  - `@tanstack/react-query` for server state caching, pagination, and loading/error states.
  - `axios` with interceptors to automatically attach JWT authorization headers.
  - `zustand` for client state: `authStore` (Host/Guest tokens and profiles) and `boothStore` (active layout, frame, captured shots, editor state).
  - `react-hook-form` + `zod` for robust client-side form validation.
- **Real-Time Client:** `socket.io-client` (v3/v4 compatible with `python-socketio` 5.x).
- **Camera & Graphics Engine:**
  - Camera: Standard HTML5 `navigator.mediaDevices.getUserMedia` (optional `react-webcam`).
  - Canvas Editor: `fabric` (v6) for multi-touch drag, resize, rotate, text, filters, and freehand drawing (`import * as fabric from 'fabric'`). Backup alternative: `react-konva`.
- **Utilities:**
  - `browser-image-compression`: Mandatory client-side image compression before upload to optimize mobile bandwidth.
  - `react-masonry-css`: Masonry grid layout for Event Album and Live Photo Wall.
  - `qrcode.react`: Client-side QR code rendering for event invitation links.
  - `react-dropzone`: Drag-and-drop file uploader for stickers and frames.
  - `file-saver`: Direct client downloads of images and ZIP files.
  - `recharts`: Analytics and telemetry charts for Host and Admin dashboards.

### 2.2 Backend Stack
- **Core Framework & Server:** FastAPI (Python 3.10+) running on ASGI server `uvicorn[standard]`.
- **File Upload Handler:** `python-multipart` for handling `multipart/form-data` image payloads.
- **Database & ORM:** PostgreSQL + `SQLAlchemy` (Async session) with `asyncpg` driver.
- **Database Migrations:** `alembic` (all schema modifications must be committed as versioned migration scripts).
- **Real-Time WebSocket Server:** `python-socketio[asyncio]` (Socket.io 5.x server with room-based event broadcasting).
- **AI Service:** `groq` Python SDK (Llama 3 model with `response_format={"type": "json_object"}`).
- **Cloud Media Storage:** `cloudinary` Python SDK for image asset hosting, dynamic transformations, and CDN distribution.
- **Authentication & Security:** `passlib[bcrypt]` for password hashing; `python-jose[cryptography]` for JWT token generation and verification; FastAPI `OAuth2PasswordBearer` for dependency injection.
- **Utilities & Streaming:**
  - `qrcode[pil]` + `Pillow` for server-side static QR image generation.
  - In-Memory ZIP Streaming: Python standard `zipfile` and `io.BytesIO` combined with asynchronous `httpx` to stream bulk event album archives directly in RAM without writing temporary files to server disk.

---

## 3. Directory Structure & Conventions

The repository follows a clean separation of concerns:

```text
SnapBooth/
├── .specify/                         # Spec Kit configuration, memory, and templates
├── docs/                             # Academic and software engineering reports
│   ├── analysis_and_design/
│   ├── management/
│   ├── requirement/
│   └── test/
├── src/
│   ├── frontend/                     # React + Vite application
│   │   ├── src/
│   │   │   ├── app/                  # Router, providers (QueryClient, SocketProvider)
│   │   │   ├── components/ui/        # Shared shadcn/ui components
│   │   │   ├── features/             # Feature-sliced modules:
│   │   │   │   ├── auth/             # Login, register, profile
│   │   │   │   ├── events/           # Host event management & creation
│   │   │   │   ├── join/             # Guest QR / passcode join
│   │   │   │   ├── booth/            # Camera studio, countdown, burst capture
│   │   │   │   ├── editor/           # Fabric.js canvas editor, frames, stickers
│   │   │   │   ├── assets/           # Sticker & asset library management
│   │   │   │   ├── ai-advisor/       # AI Concept Advisor prompt bar & chips
│   │   │   │   ├── album/            # Event album masonry gallery & moderation
│   │   │   │   ├── wall/             # Live Photo Wall projector route
│   │   │   │   └── admin/            # Super-admin governance dashboard
│   │   │   ├── lib/                  # api.ts (axios), socket.ts, utils.ts
│   │   │   ├── stores/               # Zustand stores (authStore, boothStore)
│   │   │   └── types/                # Shared TypeScript interfaces (Event, Photo, Asset, User)
│   │   ├── package.json
│   │   └── vite.config.ts
│   └── backend/                      # FastAPI Python application
│       ├── app/
│       │   ├── api/                  # API routers (v1 endpoints by domain)
│       │   ├── core/                 # Config (pydantic-settings), security, auth dependencies
│       │   ├── db/                   # Database session, base models, migrations
│       │   ├── models/               # SQLAlchemy ORM models (User, Event, Photo, Asset)
│       │   ├── schemas/              # Pydantic schemas (Request / Response validation)
│       │   └── services/             # Business logic (Cloudinary, Groq AI, ZIP streamer, SocketIO)
│       ├── alembic/                  # Database migration versions
│       ├── requirements.txt
│       └── main.py
└── .gitignore
```

---

## 4. Coding Standards & Best Practices

### 4.1 Backend (Python / FastAPI)
1. **Type Strictness & Validation:** Mandatory Python type hints on all functions. Every incoming request payload and outgoing response MUST be validated using **Pydantic schemas**. Bare `dict` or untyped JSON payloads are strictly prohibited in API routes.
2. **Asynchronous Execution:** All database queries, external network calls (Cloudinary, Groq API), and WebSocket operations MUST use `async def` and `await` to prevent blocking the ASGI event loop.
3. **Database Transactions:** Always commit transactions within an async session context manager. Explicitly handle rollbacks upon exception.
4. **Naming Conventions:**
   - Functions, variables, and modules: `snake_case`
   - Classes, Pydantic models, and SQLAlchemy classes: `PascalCase`
   - Database tables: plural `snake_case` (e.g., `users`, `events`, `photos`, `assets`)
   - Environment variables: `UPPER_SNAKE_CASE`
5. **Uniform API Response Format:** Successful REST API responses must adhere to the standardized structure:
   ```json
   {
     "success": true,
     "data": {},
     "message": "Operation completed successfully"
   }
   ```
6. **Error Handling & Sanitization:** Use standard FastAPI `HTTPException` with meaningful error codes (400, 401, 403, 404, 422, 500). Never leak raw stack traces, database schema details, or sensitive server paths in client responses.

### 4.2 Frontend (React / TypeScript)
1. **TypeScript Everywhere:** Strict typing across all components, props, hooks, and stores. Avoid `any` at all costs. Share domain interfaces (`Event`, `Photo`, `Asset`, `User`) across features.
2. **Modular Slicing:** Code must be organized by feature inside `src/features/`. Cross-cutting UI components belong in `src/components/ui/`.
3. **API Contract Generation:** Use OpenAPI contracts (`openapi-typescript`) to synchronize types directly from FastAPI's auto-generated `/docs` schema.
4. **Mock Service Worker (MSW):** Frontend developers must use MSW to mock backend endpoints during early sprint phases, enabling independent UI development before live API readiness.

---

## 5. Critical Technical Constraints & Browser Gotchas

All developers and AI assistants must observe the following platform quirks:

1. **HTTPS is Mandatory for Camera Access:** Modern browsers strictly restrict `navigator.mediaDevices.getUserMedia` to secure contexts (HTTPS), except for `localhost`. Testing on physical mobile devices requires deployment to a staging server with SSL (e.g., Vercel) or a secure tunnel (e.g., `ngrok`).
2. **iOS Safari Video Attributes:** Any `<video>` element used for live camera preview MUST declare the following attributes: `playsInline={true}`, `muted={true}`, and `autoPlay={true}`. Omitting these causes video streams to fail completely on WebKit / iOS.
3. **Canvas Taint & Cloudinary CORS:** When loading custom frames or stickers from Cloudinary into Fabric.js / HTML5 Canvas, elements must be created with `crossOrigin="anonymous"`. Cloudinary must return valid `Access-Control-Allow-Origin` headers. Failing to do so will "taint" the canvas, causing `canvas.toBlob()` export to throw a fatal security exception.
4. **Mirror Mode Preview vs. Export:** Camera live preview should be mirrored via CSS (`transform: scaleX(-1)`). When rendering onto the export canvas, developers must invert the context horizontally (`ctx.scale(-1, 1)`) so that the exported composite image matches what the user saw during capture.
5. **Camera Aspect Ratio Crop:** Mobile and webcam video feeds are frequently 16:9, while photobooth layout slots are 4:3 or 1:1. When transferring a video frame to canvas, code must calculate center-cropping using `object-fit: cover` math to avoid distorting or stretching faces.
6. **Projector & Live Wall Stability:** The Live Photo Wall route (`/wall`) must implement the **Screen Wake Lock API** and **Fullscreen API** to keep projector displays awake throughout an event. When mounting, the page must first fetch existing photos via REST, connect to the Socket.io event room, deduplicate incoming photos by `photo.id`, and include auto-reconnect handling for network drops.
7. **Cross-Browser Canvas Filters:** Standard `ctx.filter` is unreliable on older WebKit / Safari browsers. All image color grading filters must utilize Fabric.js built-in shader/filter classes rather than raw canvas context filters.

---

## 6. Git Workflow & Collaboration Guidelines

1. **Branching Strategy:**
   - `main`: Production-ready releases only. Protected; direct pushes are strictly prohibited.
   - `develop`: Integration branch for completed features.
   - `feature/<feature-name>`: Working branch for individual tasks (e.g., `feature/camera-capture`, `feature/canvas-editor`).
2. **Pull Request & Code Review:**
   - Every feature must be merged into `develop` via a GitHub Pull Request (PR).
   - Each PR requires at least **one peer code review** before merging.
   - No broken builds or lint/type errors may be merged.
3. **Task Tracking:** Every pull request and commit must reference its corresponding Jira issue key (e.g., `SB-11: implement camera capture preview`).
