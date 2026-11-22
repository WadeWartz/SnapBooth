# PA3-2026 — SnapBooth

**CS300 / CSC13002 — Introduction to Software Engineering**\
**Project Assignment 3 (PA3-2026)**\
**Team:** Group 03\
**Project:** SnapBooth

---

## Contents

- [A - Revised Project Plan - 2nd Submission](#a---revised-project-plan---2nd-submission)
  - [1. Revision Overview & Changes Summary](#1-revision-overview--changes-summary)
  - [2. Updated Project Schedule & Milestone Roadmap](#2-updated-project-schedule--milestone-roadmap)
  - [3. Updated Task Assignments & Sprint Planning](#3-updated-task-assignments--sprint-planning)
  - [4. Revised Risk Management & Mitigations](#4-revised-risk-management--mitigations)
- [B - Detailed Vision Document - 2nd Submission](#b---detailed-vision-document---2nd-submission)
  - [1. Product Positioning & Problem Statement](#1-product-positioning--problem-statement)
  - [2. Stakeholders & User Persona Descriptions](#2-stakeholders--user-persona-descriptions)
  - [3. Alternatives & Competitor Analysis](#3-alternatives--competitor-analysis)
  - [4. Target User Environments & Technical Constraints](#4-target-user-environments--technical-constraints)
  - [5. Detailed Product Functional Requirements](#5-detailed-product-functional-requirements)
  - [6. Detailed Non-Functional Requirements](#6-detailed-non-functional-requirements)
- [C - Use-Case Model](#c---use-case-model)
  - [1. System Actor Catalog](#1-system-actor-catalog)
  - [2. System-Wide Use-Case Summary Matrix](#2-system-wide-use-case-summary-matrix)
  - [3. Subsystem / Functional Group Use-Case Diagrams](#3-subsystem--functional-group-use-case-diagrams)
- [D - Use-Case Specification](#d---use-case-specification)
  - [1. Specification Guidelines & Template](#1-specification-guidelines--template)
  - [2. Detailed Use-Case Specifications & UI Prototypes](#2-detailed-use-case-specifications--ui-prototypes)
- [E - Implement 1 Functional Group using Spec Kit](#e---implement-1-functional-group-using-spec-kit)
  - [1. Selected Functional Group Overview](#1-selected-functional-group-overview)
  - [2. Spec-Driven Development Workflow (Spec Kit Traceability)](#2-spec-driven-development-workflow-spec-kit-traceability)
  - [3. End-to-End Full-Stack Implementation Details](#3-end-to-end-full-stack-implementation-details)
  - [4. Video Demonstration & Deliverables Link](#4-video-demonstration--deliverables-link)
- [F - AI Usage Report and Weekly Report](#f---ai-usage-report-and-weekly-report)
  - [1. Weekly Report (Sprint 3)](#1-weekly-report-sprint-3)
  - [2. AI Usage Report](#2-ai-usage-report)
- [Submission Verification & Git Commit Log](#submission-verification--git-commit-log)

---

## A - Revised Project Plan - 2nd Submission

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Trần Quang Minh, Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng

> **Note:** All revisions compared to the PA2-2026 submission are tracked in detail in [`Changes.md`](Changes.md).

### 1. Revision Overview & Changes Summary

In PA2-2026, the Project Plan only detailed tasks up to the first week of Sprint 3 (`SB-58`–`SB-64`) and deferred Sprint 4 and Sprint 5 planning. Because formal TA review feedback on PA2 had not yet been received prior to Sprint 3 completion, the team conducted a comprehensive **internal self-review** and updated this Project Plan with concrete Sprint 3 execution data and full downstream planning:

- **Sprint 3 Scope Consolidation:** Selected **Functional Group 4 — Camera Capture** (live on-screen WebRTC camera preview, countdown/burst capture, and direct photo persistence to the database/cloud storage without post-capture editing) as the primary end-to-end full-stack deliverable for PA3 (Section E).
- **Complete Sprint 4 & Sprint 5 Roadmap:** Replaced the PA2 placeholder in Section 4.2 with concrete feature targets and module ownership for **Sprint 4 (PA4)**—specifically **Functional Group 6 (Photo Editor)** and **Functional Group 8 (Event Album & Gallery)**—and **Sprint 5 (PA5)**—remaining modules, AI Concept Advisor integration, and formal test suite execution.
- **Refined Team & Module Ownership:** Aligned individual developer assignments with the backend and full-stack architecture matrix (`Feature 1–10` + `AI Concept Advisor`).
- **Expanded Risk Register:** Added **RSK-06** (Real-time WebSocket concurrency for Event Album / Live Wall) and **RSK-07** (HTTPS secure context enforcement for mobile WebRTC camera testing).

### 2. Updated Project Schedule & Milestone Roadmap

The SnapBooth engineering lifecycle follows **5 sequential Scrum Sprints** aligned with course assignments (`PA1` through `PA5`). The revised Build and Release Plan now spans the full semester:

| Build Version | Release Milestone | Target Sprint / Date | Target Features & Functional Scope | Testing & Quality Gate Focus |
|---|---|---|---|---|
| **Build v0.1** | Repository Scaffold | Sprint 1 (2026-10-25) | Monorepo structure, environment setup, `.gitignore`, initial proposal & survey (`PA1`). | Toolchain verification, clean repository clone check. |
| **Build v0.2** | Spec Kit & Foundation | Sprint 2 (2026-11-05) | Spec Kit setup, `constitution.md`, Jira backlog, initial Project Plan & Vision Document (`PA2`). | Spec Kit template validation, team training sign-off. |
| **Build v0.3** | Core Auth, Assets & Camera Capture (End-to-End) | Sprint 3 (2026-11-25) | Auth/Session/Asset Backend (`SB-62`–`SB-64`), Landing/Auth UI (`SB-58`–`SB-61`), Use-Case Model & UI Prototypes (`UC01`–`UC12`), and **End-to-End Camera Capture + DB Persistence** (Functional Group 4). | WebRTC live camera preview on browsers, photo capture persistence to database, API contract & integration tests (`pytest`). |
| **Build v0.4** | Photo Editor & Real-Time Event Album | Sprint 4 (PA4) | C4 Architecture Diagrams, Revised Use-Case Specifications, and **2 End-to-End Functional Groups**: **Feature 6 (Photo Editor)** & **Feature 8 (Event Album & Gallery / Live Wall)**. | Fabric.js canvas manipulation & CORS export checks, Socket.IO room broadcast & 50-concurrent-user async upload stress testing. |
| **Build v0.5** | Full Integrated Product & QA Release | Sprint 5 (PA5) | **AI Concept Advisor** (Groq Llama 3), **Sharing & Bulk ZIP Export** (Feature 9), **Admin & Moderation** (Feature 10), and Formal Test Suite (50+ test cases). | End-to-end UAT across Mobile/Desktop/16:9 Projector, performance & security verification, live oral demo. |

### 3. Updated Task Assignments & Sprint Planning

#### 3.1. Team Module Ownership Matrix

| Team Member | Primary Role | Assigned Functional Modules (Backend & Full-Stack) |
|---|---|---|
| **Phạm Nguyễn Thanh Tùng** | Project Manager / Scrum Master + Full-Stack Dev | Feature 1 (Authentication & Account), Feature 2 (Session & Event Management), Code Merge & Release Governance. |
| **Trần Quang Minh** | Frontend Lead + Full-Stack Dev | Responsive UI Architecture (`React 19 + Tailwind v4`), Landing/Auth Pages, Fabric.js Canvas Editor UI, Dashboards. |
| **Nguyễn Minh Hoàng** | Full-Stack Developer | Feature 3 (Guest Join & Access), Feature 4 (Camera Capture), Feature 5 (Layout & Frame Selection), Feature 6 (Photo Editor Backend/Integration). |
| **Phan Ngọc Duy** | Backend Lead + AI Specialist | AI Concept Advisor (Groq Llama 3 + Scoring Engine), Feature 7 (Sticker & Asset Management), Code Merge & Security Review. |
| **Phạm Lâm Quyền** | Backend Developer | Feature 8 (Event Album & Gallery / Socket.IO), Feature 9 (Sharing & Bulk ZIP Download), Feature 10 (Admin & Moderation). |

#### 3.2. Sprint 3 (PA3) Execution & Sprint 4–5 Forecast

| Sprint | Key Work Packages / Jira Scope | Owner(s) | Reviewer(s) | Status / Target |
|---|---|---|---|---|
| **Sprint 3 (PA3)** | `SB-58`–`SB-61`: Landing, Login, Register, Forgot Password UI | Trần Quang Minh | Nguyễn Minh Hoàng | Completed / In Review |
| **Sprint 3 (PA3)** | `SB-62`–`SB-64`: Backend Auth/RBAC, Session/Event Mgmt, Sticker/Asset Mgmt | Tùng, Duy | Phạm Lâm Quyền | Completed |
| **Sprint 3 (PA3)** | `SB-69`–`SB-71`, `SB-88`–`UC12`: Use-Case Model (Mermaid), 12 Use-Case Specs & UI Prototypes | Quyền, Duy, Minh | Phạm Nguyễn Thanh Tùng | Completed |
| **Sprint 3 (PA3)** | **PA3 End-to-End Group (Feature 4):** Camera Capture Frontend (Live `getUserMedia` + Capture) + Photo DB Persistence | Nguyễn Minh Hoàng, Tùng | Duy, Quyền | Sprint 3 Target |
| **Sprint 4 (PA4)** | **PA4 Group 1 (Feature 6 — Photo Editor):** Fabric.js Canvas Editor, Stickers/Frames/Text/Filters + API integration | Trần Quang Minh, Hoàng | Phạm Nguyễn Thanh Tùng | Planned (Sprint 4) |
| **Sprint 4 (PA4)** | **PA4 Group 2 (Feature 8 — Event Album & Gallery):** Shared Gallery, Socket.IO Real-Time Live Wall & Host Moderation | Phạm Lâm Quyền, Duy | Trần Quang Minh | Planned (Sprint 4) |
| **Sprint 4 (PA4)** | Software Architecture (C4 Level 1–3 + Deployment Diagram) & Revised Use-Case Specs | All Members | Phạm Nguyễn Thanh Tùng | Planned (Sprint 4) |
| **Sprint 5 (PA5)** | AI Concept Advisor (`Groq`), Bulk ZIP Export (`io.BytesIO`), Admin Governance (`UC12`), 50+ Test Cases & Final Demo | All Members | Peer Cross-Review | Planned (Sprint 5) |

### 4. Revised Risk Management & Mitigations

In addition to `RSK-01` through `RSK-05` established in PA2, two operational risks identified during Sprint 3 implementation and Sprint 4 planning are added:

| Risk ID | Category | Description | Mitigation Strategy |
|---|---|---|---|
| **RSK-01** | Technical / Hardware | **Camera & Canvas Browser Incompatibilities:** Differing mobile browser implementations (iOS Safari WebKit vs. Android Chrome) may cause permission errors or canvas scaling distortions. | Enforce standard WebRTC `getUserMedia` constraints with `playsInline`/`muted`/`autoPlay`, center-crop using `object-fit: cover` math, and test early on physical iOS/Android devices. |
| **RSK-02** | External Service | **Groq API Rate Limits or Latency:** AI Concept Advisor depends on Groq API availability. | Use single-shot JSON extraction, database/in-memory caching, 2.5s–3s client timeout, and deterministic rule-based keyword fallback. |
| **RSK-03** | Team / Resource | **Member Unavailability or Workload Imbalance:** Academic midterms or schedule conflicts may delay sprint deliverables. | Cap Jira sub-tasks at `<= 8 hours`, maintain pair-development backups, and rebalance tasks during bi-weekly Scrum standups. |
| **RSK-04** | Project Scope | **Scope Creep in Photo Editor (Sprint 4):** Over-engineering vector/animation features could delay Feature 6 delivery. | Freeze MVP Photo Editor to essential operations: frame overlay, sticker drag/rotate/scale, text captions, and color filter presets. |
| **RSK-05** | Integration / Quality | **Spec Drift & API Contract Mismatches:** Parallel FE/BE work may cause schema divergence. | Follow Spec Kit specification-first contracts (`spec.md`, `contracts/`), OpenAPI validation, and cross-team PR reviews. |
| **RSK-06** *(New)* | Performance / Real-Time | **WebSocket & Upload Bottlenecks in Event Album (Sprint 4):** 50 concurrent guests uploading photos simultaneously during Feature 8 testing may saturate server connections or drop Socket.IO events. | Enforce client-side image compression (`browser-image-compression`), asynchronous FastAPI/Cloudinary uploads, Socket.IO room isolation, and `auto-reconnect` + REST resync (`photo.id` deduplication). |
| **RSK-07** *(New)* | Security / Environment | **HTTPS Requirement for Mobile Camera Capture:** Browsers block `navigator.mediaDevices.getUserMedia` on non-HTTPS remote origins, blocking mobile testing of Feature 4. | Develop locally on `localhost` and use SSL-enabled staging deployments (Vercel) or HTTPS tunnels (`ngrok`) for physical mobile device verification. |

---

## B - Detailed Vision Document - 2nd Submission

**Performed by:** Phạm Lâm Quyền, Phan Ngọc Duy, Nguyễn Minh Hoàng | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền, Phan Ngọc Duy, Nguyễn Minh Hoàng

> **Note:** All revisions compared to the PA2-2026 submission are tracked in detail in [`Changes.md`](Changes.md).

### 1. Product Positioning & Problem Statement

#### 1.1. Problem Statement

| Element | Description |
|---|---|
| **The problem of** | Event organizers and attendees having to rely on separate tools, expensive physical kiosks, or manual photo-sharing methods to capture, customize, collect, and display event photos. |
| **Affects** | Event hosts, event organizers, guests attending weddings, birthday parties, corporate galas, and platform administrators. |
| **The impact of which is** | Reduced guest interactivity, physical queue bottlenecks, scattered memories across personal devices, and lack of real-time moderation or centralized album archiving. |
| **A successful solution would be** | A zero-install, responsive web-based photobooth platform uniting QR-code guest onboarding, in-browser camera capture, canvas decoration with AI styling recommendations, real-time Live Photo Wall projection, and centralized moderated albums. |

#### 1.2. Product Position Statement

| Element | Description |
|---|---|
| **For** | Event organizers, event hosts, and event attendees seeking a frictionless, interactive way to capture and share celebration memories. |
| **Who** | Need an integrated platform to configure digital photobooth sessions, customize multi-shot photo strips, and aggregate guest photos in real time. |
| **The product name** | **SnapBooth** |
| **That** | Is a responsive web-based event photobooth and collaborative live-album platform accessible via QR code without native app installation. |
| **Unlike** | Traditional physical photobooth rentals or standalone gallery apps that only address either photo capture or photo collection in isolation. |
| **Our product** | Combines live WebRTC multi-shot capture, interactive Fabric.js strip decoration, QR-based guest onboarding, real-time Socket.IO Live Photo Wall projection, bulk ZIP archival, and a single-shot **AI Concept Advisor** powered by Groq Llama 3. |

### 2. Stakeholders & User Persona Descriptions

#### 2.1. Stakeholder Summary

| Stakeholder | Description | Key Needs & Expectations |
|---|---|---|
| **Direct Users (Guest, Host, Admin)** | Individuals interacting directly with SnapBooth across mobile, desktop, and projector interfaces. | Guests need fast zero-login capture & sharing; Hosts need easy event setup, QR generation, live moderation, and bulk export; Admins need platform-wide oversight and abuse takedown. |
| **Customers** | Couples, event planners, companies, or individuals adopting SnapBooth for their events. | An engaging, reliable, zero-hardware photobooth solution that elevates event atmosphere and preserves memories. |
| **Development Team** | Group 03 engineers responsible for specification, architecture, implementation, and QA. | Clear traceability from Vision & Use Cases (`UC01`–`UC12`) to Spec Kit specs, code, and tests. |
| **External Service Providers** | Cloud infrastructure and API providers (Cloudinary, Groq, Vercel, Render, Neon/Supabase). | Valid API usage, secure credential handling, and adherence to free/educational tier quotas. |

#### 2.2. Direct User Roles & Personas

| User Role | Authentication Model | Core Responsibilities & System Interactions |
|---|---|---|
| **Guest (Attendee)** | Ephemeral Guest Mode (Scoped Guest JWT, zero registration) | Scans event QR code or enters passcode (`UC01`), captures multi-shot photos with countdown & retake (`UC02`), decorates strips in Canvas Editor (`UC03`), uses AI Concept Advisor (`UC09`), exports/shares personal strips (`UC04`), and browses/reports in the Event Album (`UC08`). |
| **Host (Event Organizer)** | Authenticated (`email` + `bcrypt` password + JWT `role='host'`) | Registers/logs in (`UC05`), creates & configures events and QR codes (`UC06`), manages custom frames/stickers (`UC11`), projects the Live Photo Wall & moderates submissions in real time (`UC07`, `UC10`), and downloads full event ZIP archives (`UC08`). |
| **System Admin** | Authenticated (`email` + `bcrypt` password + JWT `role='admin'`) | Monitors global telemetry and live events, suspends/reactivates Host accounts with instant `session_revision` revocation, and executes universal takedowns on reported photos (`UC12`). |

### 3. Alternatives & Competitor Analysis

Based on the PA1 market survey and Sprint 3 implementation progress, SnapBooth is positioned against two key reference platforms—**PhotoXinhh** (focused on in-browser capture & strip decoration) and **Kululu** (focused on QR-based event photo collection & Live Photo Wall):

| Evaluation Criteria | PhotoXinhh | Kululu | SnapBooth (PA3 Status) |
|---|---|---|---|
| **Zero-Install Web Access** | Yes | Yes | **Yes** (Responsive React 19 PWA-ready web app) |
| **QR-Code / Passcode Guest Join** | Not primary focus | Yes | **Implemented (BE)** (`SB-63` Session/Event API + Guest JWT) |
| **In-Browser Multi-Shot Camera Capture** | Yes | Not primary focus | **Implemented in Sprint 3** (PA3 Functional Group 4: Live WebRTC + DB persistence) |
| **Canvas Strip Editor (Frames & Stickers)** | Yes | Not primary focus | **Scheduled Sprint 4** (PA4 Functional Group 6: Fabric.js Editor) |
| **Centralized Shared Event Album** | Not primary focus | Yes | **Scheduled Sprint 4** (PA4 Functional Group 8: Masonry Album) |
| **Real-Time Live Photo Wall & Moderation** | Not primary focus | Yes | **Scheduled Sprint 4** (Socket.IO room sync + Host moderation) |
| **AI Concept Advisor (Intent-to-Asset)** | No | No | **Scheduled Sprint 5** (Groq Llama 3 single-shot JSON extraction) |
| **Bulk ZIP Export (Zero Local Disk)** | No | Yes (Paid tiers) | **Scheduled Sprint 5** (In-memory `io.BytesIO` streaming, free tier) |

**Competitive Advantage:** Rather than forcing organizers to choose between a fun photobooth editor (*PhotoXinhh*) or a shared event gallery (*Kululu*), SnapBooth unifies the entire capture-to-projection pipeline into one cohesive, zero-cost web platform enhanced by deterministic AI asset matching.

### 4. Target User Environments & Technical Constraints

SnapBooth operates across three distinct runtime environments plus cloud backend infrastructure:

- **Guest Environment (Mobile-First Web):**
  - Accessed primarily via iOS Safari (`>= 16`) and Android Chrome (`>= 110`) on smartphones; requires `playsInline`, `muted`, and `autoPlay` attributes on HTML5 `<video>` streams.
  - Requires **HTTPS** (or `localhost` in dev) for `navigator.mediaDevices.getUserMedia` camera access.
  - Client-side compression (`browser-image-compression`) and Canvas rasterization execute locally to minimize mobile bandwidth usage.
- **Host & Admin Environment (Desktop / Tablet Web):**
  - Accessed via modern desktop/tablet browsers (Chrome, Edge, Firefox, Safari) for event creation, moderation consoles, asset uploads, and system governance dashboards.
- **Venue Projector / Smart TV Environment (`16:9` Live Photo Wall):**
  - Runs in fullscreen browser mode on venue projectors or smart TVs; utilizes the **Fullscreen API** and **Screen Wake Lock API** to prevent display sleep, with Socket.IO `auto-reconnect` and `photo.id` deduplication for unstable venue Wi-Fi.
- **Cloud & Server Environment (Zero Local Disk Policy):**
  - Frontend hosted on Vercel/Netlify; FastAPI ASGI backend on Render; PostgreSQL on Neon/Supabase; media binaries stored exclusively on **Cloudinary CDN** (with `crossOrigin="anonymous"` CORS headers for Canvas export); AI inference via **Groq Cloud API**.

### 5. Detailed Product Functional Requirements

The platform comprises **10 Core Functional Groups** plus the flagship **AI Concept Advisor**, directly mapped to the 12 Use Cases (`UC01`–`UC12`):

| Functional Group | Core Capabilities & Scope | Mapped Use Case(s) | Delivery Phase |
|---|---|---|---|
| **1. Authentication & Account** | Host/Admin registration, login, bcrypt hashing, JWT RBAC (`host`, `admin`), instant session revocation (`session_revision`), and ephemeral Guest Mode. | `UC05`, `UC12` | Backend Done (`SB-62`); Auth UI (`SB-59`–`SB-61`) |
| **2. Photobooth Session & Event Mgmt** | Event CRUD, layout/timer/moderation configuration, lifecycle states (`Active`, `Locked`, `Archived`), unique QR & 6-char passcode generation. | `UC06` | Backend Done (`SB-63`) |
| **3. Guest Join & Access** | QR scan redirect, manual passcode entry, optional nickname (fallback `Guest #XXXX`), scoped Guest JWT issuance. | `UC01` | Backend Done (`SB-63`) |
| **4. Camera Capture** | Live WebRTC `getUserMedia` preview, mirror toggle, front/rear switch, 3s/5s countdown, burst capture, individual shot retake (max 3), and DB photo persistence. | `UC02` | **PA3 End-to-End Deliverable** |
| **5. Layout & Frame Selection** | Classic `1x4` vertical strip, `2x2` square grid, single/polaroid layouts, and themed event frame overlays. | `UC02`, `UC03` | Sprint 3 / Sprint 4 |
| **6. Photo Editor** | Interactive Fabric.js HTML5 Canvas editor supporting sticker drag/rotate/scale (max 20 stickers), custom text, color filters (`Vintage`, `B&W`, `Warm`, `Pastel`), and CORS-safe export. | `UC03` | **PA4 Target (Group 1)** |
| **7. Sticker & Asset Management** | Host/Admin upload (`PNG`, `JPG`, `WEBP`, max `5MB`) to Cloudinary with structured metadata tags (`Theme`, `Mood`, `Color`, `"Others"` fallback) and GIN-indexed PostgreSQL search. | `UC11` | Backend Done (`SB-64`) |
| **8. Event Album & Gallery** | Shared Masonry gallery, Lightbox high-res inspection (`300 DPI`), real-time Socket.IO Live Photo Wall (`< 2s` appear, `< 500ms` takedown), and Host Pre-Moderation console. | `UC07`, `UC08`, `UC10` | **PA4 Target (Group 2)** |
| **9. Sharing & Download** | Personal `PNG`/`JPEG` strip download, shareable links/QR (`UC04`), and one-click Host Bulk ZIP download streamed via `io.BytesIO` (`UC08`). | `UC04`, `UC08` | Sprint 4 / Sprint 5 |
| **10. Admin & Moderation** | Platform telemetry dashboard, Host ban/unban with immediate token revocation, and universal takedown of guest-reported photos. | `UC12` | Sprint 5 |
| **AI Feature: Concept Advisor** | Single-shot Groq Llama 3 intent extraction returning JSON aesthetic tags, deterministic scoring against asset metadata (100% excluding `"Others"`), and zero-cost client tag switching. | `UC09` | Sprint 5 |

### 6. Detailed Non-Functional Requirements

SnapBooth enforces the following measurable quality attributes carried forward and refined from PA2:

#### 6.1. Applicable Standards
| ID | Requirement |
|---|---|
| **NFR-STD-01** | The system shall follow standard web development practices and use technologies compatible with modern web browsers. |
| **NFR-STD-02** | The user interface shall follow responsive web design principles to provide a consistent experience across mobile, tablet, desktop, and `16:9` projector screens. |
| **NFR-STD-03** | The system shall follow WCAG 2.1 Level AA guidelines where applicable, including readable text, sufficient color contrast, and accessible interface controls. |
| **NFR-STD-04** | The system shall follow OWASP security recommendations to mitigate common web application vulnerabilities. |

#### 6.2. Performance Requirements
| ID | Requirement |
|---|---|
| **NFR-PER-01** | Under normal network conditions, main pages shall finish loading within 3 to 5 seconds for at least 95% of requests. |
| **NFR-PER-02** | At least 95% of standard API requests (excluding file uploads and external AI calls) shall respond within 2 seconds under normal operating conditions. |
| **NFR-PER-03** | The system shall support at least 30–50 concurrent guests participating in the same event without significant degradation of core photobooth functions. |
| **NFR-PER-04** | The system shall support photo uploads up to 10 MB (and asset uploads up to 5 MB); under >= 7 Mbps upload speed, uploads should complete within 10 seconds. |
| **NFR-PER-05** | The AI Concept Advisor should return recommendations within 1.5–5 seconds under normal external API conditions, falling back deterministically if Groq API times out (`> 3s`). |
| **NFR-PER-06** | Approved photos shall appear on the Live Photo Wall within 2 seconds under normal network conditions, and emergency photo takedowns shall propagate within 500ms. |

#### 6.3. Security Requirements
| ID | Requirement |
|---|---|
| **NFR-SEC-01** | All production client-server communication shall use HTTPS (required for mobile WebRTC camera access and data-in-transit protection). |
| **NFR-SEC-02** | Host and Admin passwords shall be hashed using salted `bcrypt`; plaintext passwords shall never be stored. |
| **NFR-SEC-03** | Role-Based Access Control (RBAC) shall strictly isolate Guest, Host, and Admin endpoints, with immediate session revocation via `session_revision`. |
| **NFR-SEC-04** | Guests shall only access events via valid QR/event codes and scoped Guest JWTs (`24h` lifespan), preventing cross-event access. |
| **NFR-SEC-05** | Uploaded files shall be validated by MIME type (`PNG`, `JPG`, `WEBP`) and file size limits before cloud storage. |
| **NFR-SEC-06** | Error responses shall never expose stack traces, passwords, API keys, tokens, or internal database schemas. |
| **NFR-SEC-07** | Secrets (`DATABASE_URL`, `GROQ_API_KEY`, Cloudinary keys) shall be managed via `.env` and excluded from Git. |

#### 6.4. Platform & Usability Requirements
| ID | Requirement |
|---|---|
| **NFR-PLT-01** | Accessible on modern Chrome (`>= 110`), Safari (`>= 16`), Edge, and Firefox across Windows, macOS, Android, and iOS. |
| **NFR-PLT-02** | Camera capture requires browser WebRTC `getUserMedia` support and explicit user permission, with file-upload fallback if denied. |
| **NFR-PLT-03** | Personal photo downloads support `PNG` and `JPEG` (`300 DPI` print quality); Host bulk exports support `.zip` streamed in memory (`io.BytesIO`). |
| **NFR-USA-01** | Guests must be able to join via QR/passcode and start capturing photos without creating an account. |
| **NFR-USA-02** | All critical states (invalid event code, denied camera permission, upload success/failure, WebSocket disconnect) must display clear user feedback. |

---

## C - Use-Case Model

**Performed by:** Phạm Lâm Quyền, Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền, Phan Ngọc Duy

### 1. System Actor Catalog

The SnapBooth system identifies the following primary and secondary actors:
- **Guest (Event Attendee):** Ephemeral users who join events via QR code or passcode without registration, capture photobooth strips, customize them with frames/stickers, and export or view event albums.
- **Host (Event Organizer):** Authenticated event organizers who create and configure event booths, manage asset/sticker libraries, host the Live Photo Wall, moderate submissions in real time, and export full event albums.
- **Admin (System Administrator):** Super-administrators who govern host accounts, monitor live platform telemetry, and enforce universal content takedowns on reported media.
- **External & Supporting Services:** Groq AI API Service (Llama 3 LLM for single-shot intent extraction), Cloudinary Media CDN (cloud image storage), Zip Archival Service (`io.BytesIO` streaming), Socket.IO / WebSocket Service, and Browser Media API (`getUserMedia`).

### 2. System-Wide Use-Case Summary Matrix

The system use cases are organized into 12 Use Cases (`UC01`–`UC12`) across 3 functional domains:

| Use Case ID | Use Case Name | Primary Actor(s) | Functional Domain |
|---|---|---|---|
| **UC01** | Guest Join & Onboarding | Guest | Photobooth Experience |
| **UC02** | Camera Studio, Capture & Retake | Guest | Photobooth Experience |
| **UC03** | Canvas Photo Strip Editor | Guest | Photobooth Experience |
| **UC04** | Final Export & Sharing | Guest | Photobooth Experience |
| **UC05** | Host Authentication & Account | Host | Host & Event Management |
| **UC06** | Event Management Dashboard | Host | Host & Event Management |
| **UC07** | Live Photo Wall & Moderation Console | Host | Host & Event Management |
| **UC08** | Event Album & Bulk ZIP Download | Guest, Host | Host & Event Management |
| **UC09** | AI Concept Advisor Bar | Guest | AI, Moderation & Admin |
| **UC10** | Host Real-Time Moderation & Venue Live Wall | Host | AI, Moderation & Admin |
| **UC11** | Asset & Sticker Library | Host, Admin | AI, Moderation & Admin |
| **UC12** | System Admin Governance | Admin | AI, Moderation & Admin |

### 3. Subsystem / Functional Group Use-Case Diagrams

#### 3.1. System-Wide Use-Case Diagram

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#e8f5e9', 'edgeLabelBackground':'#ffffff', 'tertiaryColor': '#f9fbe7'}}}%%
flowchart LR
    classDef actorStyle fill:#fff3e0,stroke:#e65100,stroke-width:2px;
    classDef coreUC fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;
    classDef extService fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;

    subgraph ActorsGroup ["System Actors & Hierarchy (Generalization)"]
        Guest(("Guest (Unauthenticated)")):::actorStyle
        RegisteredUser(("Registered User (Authenticated)")):::actorStyle
        Host(("Event Host")):::actorStyle
        Admin(("System Admin")):::actorStyle

        Host -->|Generalization| RegisteredUser
        Admin -->|Generalization| RegisteredUser
    end

    subgraph ExternalGroup ["External Services"]
        Groq["Groq AI API (Llama 3)"]:::extService
        Cloudinary["Cloudinary CDN"]:::extService
    end

    subgraph SnapBooth ["SnapBooth System Boundary (12 Use Cases)"]
        subgraph Photobooth ["1. Photobooth Experience"]
            UC01(["UC01: Guest Join & Onboarding"]):::coreUC
            UC02(["UC02: Camera Studio, Capture & Retake"]):::coreUC
            UC03(["UC03: Canvas Photo Strip Editor"]):::coreUC
            UC04(["UC04: Final Export & Sharing"]):::coreUC
        end

        subgraph HostMgmt ["2. Host & Event Management"]
            UC05(["UC05: Host Authentication & Account"]):::coreUC
            UC06(["UC06: Event Management Dashboard"]):::coreUC
            UC07(["UC07: Live Photo Wall & Moderation Console"]):::coreUC
            UC08(["UC08: Event Album & Bulk ZIP Download"]):::coreUC
        end

        subgraph AIAdmin ["3. AI, Asset Library & Admin Governance"]
            UC09(["UC09: AI Concept Advisor Bar"]):::coreUC
            UC10(["UC10: Host Real-Time Moderation & Venue Live Wall"]):::coreUC
            UC11(["UC11: Asset & Sticker Library"]):::coreUC
            UC12(["UC12: System Admin Governance"]):::coreUC
        end
    end

    RegisteredUser --> UC05

    Guest --> UC01
    Guest --> UC02
    Guest --> UC03
    Guest --> UC04
    Guest --> UC08
    Guest --> UC09

    Host --> UC06
    Host --> UC07
    Host --> UC08
    Host --> UC10
    Host --> UC11

    Admin --> UC11
    Admin --> UC12

    UC08 -.->|"«extend»"| UC01
    UC09 -.->|"«extend»"| UC03
    UC03 -.->|"«include»"| UC11
    UC07 -.->|"«extend»"| UC04
    UC06 -.->|"«include»"| UC05
    UC12 -.->|"«extend»"| UC08

    UC09 -.-> Groq
    UC07 -.-> Cloudinary
    UC08 -.-> Cloudinary
    UC10 -.-> Cloudinary
    UC11 -.-> Cloudinary
```

#### 3.2. Subsystem 1: Photobooth Experience (`UC01`–`UC04`)

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#e8f5e9', 'edgeLabelBackground':'#ffffff', 'tertiaryColor': '#f9fbe7'}}}%%
flowchart LR
    classDef actorStyle fill:#fff3e0,stroke:#e65100,stroke-width:2px;
    classDef coreUC fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;
    classDef extService fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;

    Guest(("Guest")):::actorStyle
    MediaAPI["Browser Media API (getUserMedia)"]:::extService
    Groq["Groq AI API"]:::extService

    subgraph Sub1 ["Subsystem: Photobooth Experience"]
        UC01(["UC01: Guest Join & Onboarding"]):::coreUC
        UC02(["UC02: Camera Studio, Capture & Retake"]):::coreUC
        UC02_Retake(["Sub-flow: Retake Individual Shot"]):::coreUC
        UC03(["UC03: Canvas Photo Strip Editor"]):::coreUC
        UC04(["UC04: Final Export & Sharing"]):::coreUC
        UC08_Ref(["UC08: Event Album View"]):::coreUC
        UC09_Ref(["UC09: AI Concept Advisor Bar"]):::coreUC
        UC11_Ref(["UC11: Asset & Sticker Library"]):::coreUC
    end

    Guest --> UC01
    Guest --> UC02
    Guest --> UC03
    Guest --> UC04

    UC08_Ref -.->|"«extend»"| UC01
    UC02_Retake -.->|"«extend»"| UC02
    UC03 -.->|"«include»"| UC11_Ref
    UC09_Ref -.->|"«extend»"| UC03
    UC04 -.->|"«include»"| UC03

    UC02 -.-> MediaAPI
    UC09_Ref -.-> Groq
```

#### 3.3. Subsystem 2: Host & Event Management (`UC05`–`UC08`)

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#e8f5e9', 'edgeLabelBackground':'#ffffff', 'tertiaryColor': '#f9fbe7'}}}%%
flowchart LR
    classDef actorStyle fill:#fff3e0,stroke:#e65100,stroke-width:2px;
    classDef coreUC fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;
    classDef extService fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;

    RegisteredUser(("Registered User")):::actorStyle
    Host(("Event Host")):::actorStyle
    Guest(("Guest")):::actorStyle
    Admin(("System Admin")):::actorStyle
    Cloudinary["Cloudinary CDN"]:::extService
    Socket["Socket.IO / WebSocket"]:::extService
    ZipSvc["Zip Archival Service"]:::extService

    Host -->|Generalization| RegisteredUser
    Admin -->|Generalization| RegisteredUser

    subgraph Sub2 ["Subsystem: Host & Event Management"]
        UC05(["UC05: Host Authentication & Account"]):::coreUC
        UC06(["UC06: Event Management Dashboard"]):::coreUC
        UC07(["UC07: Live Photo Wall & Moderation Console"]):::coreUC
        UC08(["UC08: Event Album & Bulk ZIP Download"]):::coreUC
        UC08_Report(["Sub-flow: Report Violating Photo"]):::coreUC
        UC12_Ref(["UC12: System Admin Governance"]):::coreUC
    end

    RegisteredUser --> UC05
    Host --> UC06
    Host --> UC07
    Host --> UC08
    Guest --> UC08
    Admin --> UC12_Ref

    UC06 -.->|"«include»"| UC05
    UC07 -.->|"«include»"| UC06
    UC08_Report -.->|"«extend»"| UC08
    UC08_Report -.->|"«include»"| UC12_Ref

    UC07 -.-> Cloudinary
    UC07 -.-> Socket
    UC08 -.-> Cloudinary
    UC08 -.-> ZipSvc
```

#### 3.4. Subsystem 3: AI, Asset Library & Admin Governance (`UC09`–`UC12`)

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'primaryColor': '#e8f5e9', 'edgeLabelBackground':'#ffffff', 'tertiaryColor': '#f9fbe7'}}}%%
flowchart LR
    classDef actorStyle fill:#fff3e0,stroke:#e65100,stroke-width:2px;
    classDef coreUC fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;
    classDef extService fill:#f3e5f5,stroke:#7b1fa2,stroke-width:1.5px;

    Guest(("Guest")):::actorStyle
    Host(("Event Host")):::actorStyle
    Admin(("System Admin")):::actorStyle
    Groq["Groq AI API"]:::extService
    Cloudinary["Cloudinary CDN"]:::extService
    Socket["Socket.IO / WebSocket"]:::extService

    subgraph Sub3 ["Subsystem: AI, Asset Library & Admin Governance"]
        UC09(["UC09: AI Concept Advisor Bar"]):::coreUC
        UC10(["UC10: Host Real-Time Moderation & Venue Live Wall"]):::coreUC
        UC11(["UC11: Asset & Sticker Library"]):::coreUC
        UC12(["UC12: System Admin Governance"]):::coreUC
        UC03_Ref(["UC03: Canvas Photo Strip Editor"]):::coreUC
        UC08_Ref(["UC08: Event Album"]):::coreUC
    end

    Guest --> UC09
    Host --> UC10
    Host --> UC11
    Admin --> UC11
    Admin --> UC12

    UC09 -.->|"«extend»"| UC03_Ref
    UC09 -.->|"«include»"| UC11
    UC12 -.->|"«include»"| UC08_Ref

    UC09 -.-> Groq
    UC10 -.-> Socket
    UC10 -.-> Cloudinary
    UC11 -.-> Cloudinary
```

---

## D - Use-Case Specification

**Performed by:** Phạm Lâm Quyền, Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền, Phan Ngọc Duy

### 1. Specification Guidelines & Template

Each Use Case specification in this section follows a standardized template covering: Use-Case ID & Name, Primary/Secondary Actors, Brief Description, Preconditions, Postconditions, Basic Flow (step-by-step table), Alternative Flows, Exception Flows, Business Rules, and UI Prototype Mockups.

### 2. Detailed Use-Case Specifications & UI Prototypes

#### USE CASE UC01: GUEST JOIN & ONBOARDING

##### 1. General Information
- **Use Case ID:** `UC01`
- **Use Case Name:** Guest Join & Onboarding
- **Primary Actor:** Event Attendee (`Guest`)
- **Secondary Actor:** None
- **Brief Description:** Allows an event attendee to access an event's photobooth by scanning a QR code or opening a link and entering a Passcode. Guests do not need to install an application, create an account, or log in. After entering a Nickname, the system creates a scoped Guest Session for that event and redirects the guest to the Camera Studio.

##### 2. Preconditions
1. The Host has created the event on SnapBooth.
2. The event is in `Active` status and allows guests to join the photobooth.
3. The guest has a device with a web browser and an active Internet connection.
4. The guest has scanned the event QR code or has a valid join link / Passcode.

##### 3. Postconditions
- **Success:** The system identifies the target event, creates a Guest Session bound to `event_id` and Nickname, issues a scoped Guest JWT Token for that event, and navigates the guest to the Camera Studio (`UC02`).
- **Failure:** No Guest Session is created if the event does not exist, the access code is invalid, or the photobooth has been closed. The system displays the error reason and appropriate next actions.

##### 4. Basic Flow
| Step | Actor (`Guest`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Guest scans the event QR code using their phone camera or opens the event join link. | System receives the URL and identifies the corresponding event code. |
| 2 | Guest opens the link in their web browser. | System displays the event Welcome page, including the event name, cover image, and Host greeting (if configured). |
| 3 | Guest reviews the event details and enters a Nickname to display on photos / album. | System displays the Nickname input field and the **"Enter Photobooth" ("Vào buồng chụp")** button. |
| 4 | Guest enters their Nickname and clicks **"Enter Photobooth"**. | System validates the event code, event status, and Nickname input. |
| 5 | Guest waits for the system to process the join request. | System creates a Guest Session, binds the session to `event_id` and Nickname, and issues a Guest JWT Token to the browser. |
| 6 | Guest proceeds into the photobooth. | System redirects the guest to the Camera Studio interface (`UC02`). |

##### 5. Alternative Flows
- **A1 — Join via Passcode instead of scanning QR:**
  1. On the join page, the guest selects the Passcode entry option.
  2. The guest enters the Passcode provided at the event.
  3. The system validates the Passcode and identifies the corresponding event.
  4. If the Passcode is valid and the event is `Active`, the system resumes from Step 3 of the Basic Flow.
  5. If the Passcode is invalid, the system prompts the guest to verify and re-enter it.
- **A2 — Guest leaves Nickname blank:**
  1. At Step 4, the guest clicks **"Enter Photobooth"** without entering a Nickname.
  2. The system automatically generates a default Nickname formatted as `Guest #[4 random digits]`.
  3. The system proceeds to create the Guest Session as in Step 5 of the Basic Flow.
- **A3 — Guest chooses to view the Event Album instead of taking photos:**
  1. On the Welcome page, the guest selects **"View Event Album" ("Xem Album Sự kiện")**.
  2. The system redirects the guest to the public Event Album page (`UC08`).
  3. The guest can only view publicly approved photos; no photobooth Guest Session is created.

##### 6. Exception Flows
- **E1 — Invalid QR Code / Passcode or Event Not Found:**
  1. The system cannot find an event matching the access code.
  2. No Guest Session is created.
  3. The system displays: *"Event not found or invalid join code. Please check your QR code / Passcode."*
  4. The guest may return to the previous page or re-enter the Passcode.
- **E2 — Event Photobooth Closed:**
  1. The system detects that the event status is `Locked` or `Archived`.
  2. The system rejects new capture session creation.
  3. The system displays: *"This event's photobooth is closed. You can only view the photo album."*
  4. The system provides a button to navigate to the public album if enabled.
- **E3 — Internet Connection Lost During Onboarding:**
  1. The browser fails to send the join request or receives no response from the Backend.
  2. The system notifies the guest of the connection interruption and does not transition to Camera Studio.
  3. The guest may retry once connectivity is restored.

##### 7. Business Rules
- **BR-01.1 — No Guest Account Required:** Guests do not need an email, password, or personal account to join an event.
- **BR-01.2 — Guest Session Scope:** Guest Sessions and Guest JWT Tokens are strictly scoped to the joined event and cannot access or modify data from other events.
- **BR-01.3 — Session Expiration:** The Guest Token has a 24-hour lifespan. After expiration, the guest must rejoin if they wish to continue.
- **BR-01.4 — Active Event Requirement:** Only events in `Active` status allow creating a Guest Session for capturing photos.
- **BR-01.5 — Default Nickname:** If no Nickname is provided, the system assigns `Guest #[4 random digits]`.

##### 8. UI Prototype Mockups
- **`UC01_Guest_Join_Welcome` — Event Welcome / Join Screen:** Displays event name, cover photo, Host greeting, Nickname input, "Enter Photobooth" CTA, Passcode entry toggle, and "View Event Album" button (mobile-first layout).  
  ![UC01 Prototype - Welcome Screen](PA3_Doc/UC01/pic1.png)  
  ![UC01 Prototype - Valid Passcode State](PA3_Doc/UC01/pic2.png)  
  *Valid Passcode entry state.*  
  ![UC01 Prototype - Invalid Passcode State](PA3_Doc/UC01/pic3.png)  
  *Invalid Passcode entry state.*

---

#### USE CASE UC02: CAMERA STUDIO, CAPTURE & RETAKE

##### 1. General Information
- **Use Case ID:** `UC02`
- **Use Case Name:** Camera Studio, Capture & Retake
- **Primary Actor:** Event Attendee (`Guest`)
- **Secondary Actor:** Device Camera / Browser Media API (`getUserMedia`)
- **Brief Description:** Enables Guests to use their web browser's camera to capture a multi-shot photo sequence according to a selected layout with an automated countdown timer. Afterward, the system displays thumbnails for review and lets guests retake individual unsatisfactory shots before proceeding to the strip editor (`UC03`).

##### 2. Preconditions
1. The guest has successfully joined an event with a valid Guest Session (`UC01`).
2. The guest's device has a camera and the browser supports `getUserMedia`.
3. The page is accessed in a secure context allowing camera usage (`HTTPS` or `localhost`).

##### 3. Postconditions
- **Success:** The raw captured photo set matching the selected layout count is stored temporarily on the client (State / IndexedDB) and is ready for the Canvas Editor (`UC03`).
- **Failure:** No complete photo set is produced if the camera fails to initialize or capture is interrupted. The system preserves captured shots in the current session where possible and informs the guest how to resume or restart.

##### 4. Basic Flow
| Step | Actor (`Guest`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Guest opens Camera Studio after joining the event. | System requests browser camera access permission. |
| 2 | Guest clicks **"Allow"** on the browser permission prompt. | System initializes the camera and renders the live video stream (`Live Viewport`). |
| 3 | Guest previews the frame, switches front/rear camera, and toggles Mirror Mode. | System updates the live preview accordingly. Mirror Mode is enabled by default. |
| 4 | Guest selects a capture layout (e.g., `1x4 Strip` or `2x2 Grid`) and countdown duration (`3s` or `5s`). | System displays the current capture configuration and required shot count. |
| 5 | Guest clicks **"Start Capture" ("Bắt đầu chụp")**. | System starts the countdown timer and displays visual/audio cues before snapping. |
| 6 | Guest holds poses in front of the camera. | When the timer reaches 0, system captures the frame, stores it temporarily on the client, and advances to the next countdown. |
| 7 | Guest continues until all shots required by the layout are completed. | System ends the burst capture session and displays the Photo Review screen with shot thumbnails. |
| 8 | Guest reviews all photos and clicks **"Continue to Decorate" ("Tiếp tục trang trí")**. | System transfers the captured photo set to the Canvas Photo Strip Editor (`UC03`). |

##### 5. Alternative Flows
- **A1 — Guest denies camera permission:**
  1. At Step 2, the guest denies or blocks camera access.
  2. The system cannot display the Live Viewport and notifies the guest that camera permission is required for live capture.
  3. The system shows basic instructions to re-enable camera access in browser settings.
  4. The system offers an **"Upload existing photo from device"** fallback if enabled.
  5. If the guest clicks retry, the system re-triggers the camera permission request.
- **A2 — Guest retakes a specific shot (Retake):**
  1. On the Photo Review screen at Step 7, the guest clicks **"Retake" ("Chụp lại")** on a specific thumbnail.
  2. The system re-opens the camera viewfinder solely for that shot slot.
  3. The system runs the countdown timer using the selected duration.
  4. Upon capture, the new photo replaces the old one at that exact slot in temporary storage.
  5. All other shots remain unchanged.
  6. The system returns to the Photo Review screen.
- **A3 — Guest changes layout before continuing:**
  1. On the Studio / Review screen, the guest returns to the configuration panel and selects a different layout if permitted.
  2. The system updates the required shot count for the new layout.
  3. If the new layout requires a different number of shots, the system informs the guest to capture additional shots or restart the session.

##### 6. Exception Flows
- **E1 — No camera detected or camera in use by another app:**
  1. The browser fails to initialize the camera stream.
  2. The system notifies the guest and advises checking the device / closing other camera applications.
  3. The guest may retry or use the photo upload fallback if supported.
- **E2 — Camera disconnected mid-session:**
  1. The video stream drops before completing the burst sequence.
  2. The system halts the countdown and reports camera disconnection.
  3. Incomplete shots are not marked as valid.
  4. The guest may reconnect the camera and resume or restart the capture session.
- **E3 — Insufficient temporary client storage:**
  1. The browser cannot store additional photos in temporary storage.
  2. The system displays an error indicating storage is full.
  3. The system prevents transitioning to `UC03` until a valid photo set is available.

##### 7. Business Rules
- **BR-02.1 — Shot Count:** A capture session produces 3–4 photos by default depending on the chosen layout.
- **BR-02.2 — Countdown Duration:** Guests may choose between 3 seconds or 5 seconds per configured booth rules.
- **BR-02.3 — Retake Limit:** Each capture session allows up to 3 retakes to prevent guests from occupying the booth for too long at crowded events.
- **BR-02.4 — Client-Side Temporary Storage:** Raw photos remain on the client during capture and are not uploaded to the Backend in this Use Case to minimize redundant data transfer.
- **BR-02.5 — Non-Destructive Retake:** Retaking one shot only replaces that specific index without deleting the remaining shots.

##### 8. UI Prototype Mockups
- **`UC02_Camera_Studio` — Camera Studio Screen:** Vertical Live Viewport, front/rear camera switch, Mirror Mode toggle, 1x4 / 2x2 layout selector, 3s / 5s countdown, active capture state, and shot progress indicator.  
  ![UC02 Prototype - Camera Studio Ready](PA3_Doc/UC02/pic4.png)  
  ![UC02 Prototype - Camera Studio Countdown](PA3_Doc/UC02/pic5.png)  
  ![UC02 Prototype - Camera Studio Completed](PA3_Doc/UC02/pic6.png)
- **`UC02_Photo_Review_Retake` — Photo Review & Retake Screen:** 3–4 thumbnail grid, per-shot Retake buttons, Retake All button, "Continue to Decorate" CTA, and retake limit indicator.  
  ![UC02 Prototype - Photo Review and Retake](PA3_Doc/UC02/pic7.png)

---

#### USE CASE UC03: CANVAS PHOTO STRIP EDITOR

##### 1. General Information
- **Use Case ID:** `UC03`
- **Use Case Name:** Canvas Photo Strip Editor
- **Primary Actor:** Event Attendee (`Guest`)
- **Secondary Actor:** Asset & Sticker Library (`UC11`)
- **Brief Description:** Allows Guests to customize their captured photos by arranging them into a photostrip layout, selecting a background color or themed frame, adding stickers, inserting text captions, and applying color filters. Powered by Fabric.js for interactive drag, rotate, and resize operations prior to export.

##### 2. Preconditions
1. The guest has completed a valid capture session in `UC02` or has an accepted photo set.
2. Temporary captured photos are available on the client.
3. Required frame and sticker assets are available in the Asset Library (`UC11`) or cached for use.

##### 3. Postconditions
- **Success:** The customized photostrip is rendered client-side into a composite PNG / JPEG image ready for `UC04` (download, share, or album submission).
- **Failure:** If the Canvas fails to load assets or render the final image, the system preserves the current editing state where possible and prompts the guest to retry.

##### 4. Basic Flow
| Step | Actor (`Guest`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Guest enters the editor screen after completing `UC02`. | System initializes the Canvas Editor and places captured photos into the selected photostrip layout slots. |
| 2 | Guest selects a strip background color or an event frame. | System updates the background/frame on the Canvas and refreshes the preview. |
| 3 | Guest opens the **"Stickers"** tab to browse the sticker library. | System displays stickers grouped by category or tags provided by the Asset & Sticker Library (`UC11`). |
| 4 | Guest taps/clicks a sticker to add it. | System inserts the selected sticker onto the Canvas. |
| 5 | Guest drags, rotates, or resizes the sticker into position. | System updates the sticker's coordinates, rotation angle, and scale in real time. |
| 6 | Guest adds custom text (e.g., wishes or date) and picks font/color. | System renders the text on the Canvas with the chosen formatting attributes. |
| 7 | Guest selects a color filter for the strip (e.g., Vintage, B&W, Warm, Pastel). | System applies the filter and updates the photostrip preview. |
| 8 | Guest reviews the result and clicks **"Finish & Export" ("Hoàn thành & Xuất ảnh")**. | System rasterizes the Canvas client-side into a composite image and transitions to Final Export & Sharing (`UC04`). |

##### 5. Alternative Flows
- **A1 — Guest requests AI styling recommendations:**
  1. In the Canvas Editor, the guest opens the AI Concept Advisor feature.
  2. The system invokes the AI styling recommendation flow specified in `UC09`.
  3. After receiving recommendations, the guest applies suggested stickers/frames and continues editing.
- **A2 — Guest modifies or deletes an added element:**
  1. The guest selects an existing sticker or text element on the Canvas.
  2. The guest deletes it or adjusts its position, size, or text content.
  3. The system updates the Canvas accordingly.
- **A3 — Guest switches frame or color filter:**
  1. The guest re-opens the frame or filter list.
  2. The guest selects a different option.
  3. The system replaces the previous selection and updates the live preview.

##### 6. Exception Flows
- **E1 — Failed to load sticker or frame from library:**
  1. The system cannot fetch a selected asset from cloud storage.
  2. The system displays a notice that the asset is temporarily unavailable and omits the broken asset from the Canvas.
  3. The guest may select another asset or retry.
- **E2 — Canvas Taint error on export:**
  1. During Canvas rasterization, the browser detects an image asset violating cross-origin (`CORS`) rules.
  2. The system reports that export failed due to an invalid asset.
  3. All Cloudinary frames/stickers must be loaded with `crossOrigin = "anonymous"` before rendering onto the Canvas.
- **E3 — Insufficient browser resources for Canvas export:**
  1. The Canvas fails to complete rendering due to device memory or performance limits.
  2. The system notifies the guest and suggests reducing elements or retrying.
  3. The system does not advance to `UC04` without a valid exported image file.

##### 7. Business Rules
- **BR-03.1 — Sticker Limit:** Maximum of 20 stickers per photostrip to maintain smooth rendering performance on mid-range mobile devices.
- **BR-03.2 — Raw Photo Preservation:** Editing actions must not mutate the original raw photos in temporary storage; only a new composite image is exported.
- **BR-03.3 — Cross-Origin Compliance:** Frames and stickers fetched from Cloudinary must enforce valid CORS configuration to prevent Canvas Taint errors.
- **BR-03.4 — Explicit Export Confirmation:** The Use Case only completes when the guest confirms the result and triggers image export.

##### 8. UI Prototype Mockups
- **`UC03_Canvas_Photo_Strip_Editor` — Canvas Photo Strip Editor Screen:** Photostrip canvas preview, Frame/Sticker/Text/Filter toolbar, asset picker panel, interactive sticker controls, and "Finish & Export" button.  
  ![UC03 Prototype - Canvas Photo Strip Editor](PA3_Doc/UC03/pic8.png)

---

#### USE CASE UC04: FINAL EXPORT & SHARING

##### 1. General Information
- **Use Case ID:** `UC04`
- **Use Case Name:** Final Export & Sharing
- **Primary Actor:** Event Attendee (`Guest`)
- **Secondary Actor:** Web Browser / Device Native Share Service (if supported)
- **Brief Description:** Enables Guests to preview their finished photostrip, export their personal photo in PNG or JPEG format, and download it directly to their device. The interface also provides sharing options via link or QR code. This Use Case handles only the guest's individual capture and is distinct from viewing or bulk-downloading the full event album (`UC08`).

##### 2. Preconditions
1. The guest has finished decorating their photostrip in `UC03`.
2. The Canvas has been rasterized into a valid output image or is ready for export.
3. The guest's browser allows file downloads.

##### 3. Postconditions
- **Success:** The personal photostrip is exported in the chosen format and downloaded to the guest's device. If sharing is selected and enabled, a share link or QR code is displayed.
- **Failure:** If export or download fails, the system displays an error message and lets the guest retry without redoing capture or editing.

##### 4. Basic Flow
| Step | Actor (`Guest`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Guest clicks **"Finish & Export"** in `UC03`. | System processes the export request and displays the Final Export screen with a preview of the completed photostrip. |
| 2 | Guest reviews the final image before downloading. | System displays the rendered output and supported file format options. |
| 3 | Guest selects `PNG` or `JPEG` format. | System records the selected export format. |
| 4 | Guest clicks **"Download Photo" ("Tải ảnh về máy")**. | System generates the file in the chosen format (if not already cached) and triggers the browser download. |
| 5 | Guest waits for the download to finish. | Browser saves the image to the device; system displays a download success message. |
| 6 | Guest optionally selects the share feature. | System displays the configured sharing method (e.g., copyable link or scannable QR code). |

##### 5. Alternative Flows
- **A1 — Guest chooses to share instead of downloading immediately:**
  1. On the Final Export screen, the guest clicks **"Share" ("Chia sẻ")**.
  2. The system displays a shareable link or QR code according to the active deployment configuration.
  3. The guest can copy the link or let another device scan the QR code.
  4. Sharing is considered complete once the system generates a valid access method.
- **A2 — Guest returns to edit the photo:**
  1. On the Final Export screen, the guest decides to make changes and clicks **"Back to Edit" ("Quay lại chỉnh sửa")**.
  2. The system navigates back to `UC03` while preserving the current Canvas state where possible.
  3. The guest continues editing and exports again.
- **A3 — Guest switches export format:**
  1. Before downloading, the guest switches between `PNG` and `JPEG`.
  2. The system re-renders the file in the newly selected format.
  3. The guest continues from Step 4 of the Basic Flow.

##### 6. Exception Flows
- **E1 — Image rendering failed:**
  1. The browser fails to convert the Canvas into a `PNG` / `JPEG` file.
  2. The system displays: *"Unable to export image. Please try again."*
  3. The guest remains on the Final Export screen or may return to `UC03`.
- **E2 — Browser blocked file download:**
  1. The browser blocks or fails to initiate the download.
  2. The system warns that the download did not complete.
  3. The guest can retry downloading or use the browser's native "Save Image" / "Open Image" option if supported.
- **E3 — Failed to generate share link or QR code:**
  1. The guest selects Share, but the system cannot generate sharing data.
  2. The system notifies that sharing is temporarily unavailable.
  3. The guest can still download the image file directly to their device.

##### 7. Business Rules
- **BR-04.1 — Personal Photo Scope:** `UC04` exports only the current session's photostrip; it does not package the entire event album.
- **BR-04.2 — Supported Formats:** Both `PNG` (high quality) and `JPEG` (lightweight) are supported.
- **BR-04.3 — Optional Sharing:** Guests can download their photo without generating or sharing a public link.
- **BR-04.4 — Separation from Event Album:** Browsing and bulk-downloading the full event album (`ZIP`) belongs exclusively to `UC08`.

##### 8. UI Prototype Mockups
- **`UC04_Final_Export_Sharing` — Personal Photo Export & Share Screen:** Completed photostrip preview, PNG/JPEG selector, "Download Photo" button, "Share" button, and QR/link display area.  
  ![UC04 Prototype - Final Export and Sharing](PA3_Doc/UC04/pic9.png)

---

#### USE CASE UC05: HOST AUTHENTICATION & ACCOUNT

##### 1. General Information
- **Use Case ID:** `UC05`
- **Use Case Name:** Host Authentication & Account
- **Primary Actor:** Event Host (`Host`)
- **Secondary Actor:** SnapBooth Authentication Service
- **Brief Description:** Provides registration, login, and session management for Event Hosts to access event administration features. Upon successful authentication, the system issues an authenticated Host session (`role = 'host'`) and grants access to the Host Dashboard. Guests do not require accounts; this Use Case applies strictly to Hosts.

##### 2. Preconditions
- **For Registration:** The user does not yet have a Host account and can access the registration page.
- **For Login:** The Host has an existing account that is active (`is_active = True`) and not suspended.
- The user has a web browser with connectivity to the SnapBooth Backend.

##### 3. Postconditions
- **Success — Registration:** A new Host account is created and stored in the database.
- **Success — Login:** Credentials are verified, a JWT Token with `host` role is issued, and the Host is redirected to the Host Dashboard (`UC06`).
- **Success — Logout:** The current session is terminated on the device, and client-side authentication credentials are cleared.
- **Failure:** No session is created if credentials are invalid or the account is inactive/suspended.

##### 4. Basic Flow

###### 4.1. Host Registration
| Step | Actor (`Host`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | User navigates to the Host Registration page. | System renders the account registration form. |
| 2 | User enters the required registration details (Full Name, Email, Password, Password Confirmation). | System validates input format and required fields. |
| 3 | User clicks **"Create Account" ("Đăng ký")**. | System checks whether the email is already registered and validates field rules. |
| 4 | User waits for registration completion. | If valid, system hashes the password, creates the Host account, and persists it in the database. |
| 5 | User proceeds to the Login page. | System confirms registration success and provides a link to log in. |

###### 4.2. Host Login
| Step | Actor (`Host`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Host navigates to the Login page. | System displays the Email and Password login form. |
| 2 | Host enters credentials and clicks **"Log In" ("Đăng nhập")**. | System sends credentials to the Backend for authentication. |
| 3 | Host waits for verification. | Backend verifies the password hash and checks account active status. |
| 4 | Host logs in successfully. | System issues a `host`-scoped JWT Token and establishes the authenticated session. |
| 5 | Host continues using the platform. | System redirects the Host to the Event Management Dashboard (`UC06`). |

###### 4.3. Host Logout
| Step | Actor (`Host`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Host selects **"Log Out" ("Đăng xuất")** from the management interface. | System receives the logout request. |
| 2 | Host confirms or completes logout. | System terminates the client session and clears stored tokens from the browser. |
| 3 | Host later returns to the platform. | System redirects to the Login page and requires re-authentication for Host routes. |

##### 5. Alternative Flows
- **A1 — Email already registered:**
  1. During registration validation, the system detects an existing account with that email.
  2. The system prevents duplicate account creation.
  3. The system notifies the user that the email already exists and suggests logging in instead.
- **A2 — Incorrect login credentials:**
  1. At Step 3 of Host Login, the email or password does not match any active record.
  2. The system rejects login and displays a generic invalid credentials notice.
  3. The Host may re-enter credentials.
- **A3 — Already authenticated Host visits Login page:**
  1. A Host with a valid active session navigates to the Login page.
  2. The system checks the existing session token.
  3. If valid, the system redirects the Host directly to the Dashboard.

##### 6. Exception Flows
- **E1 — Host account suspended or disabled:**
  1. Host attempts to log in.
  2. Backend detects `is_active = False`.
  3. The system refuses to issue a JWT Token and displays an account suspension notice.
- **E2 — Authentication Backend unavailable:**
  1. The browser receives no valid response from the authentication service.
  2. The system notifies the user that login/registration is temporarily unavailable and allows retrying later.
- **E3 — Expired or invalid JWT Token:**
  1. Host accesses a protected endpoint with an expired or revoked token.
  2. Backend returns `401 Unauthorized`.
  3. Frontend clears the stale session and redirects the Host to the Login page.

##### 7. Business Rules
- **BR-05.1 — Role Isolation:** Only accounts with `role = 'host'` may access Host Dashboard routes; Guest tokens cannot access Host APIs.
- **BR-05.2 — Frictionless Guest Access:** Event attendees continue using Guest Join (`UC01`) without registration.
- **BR-05.3 — Unique Host Email:** Each Host account is uniquely identified by email address.
- **BR-05.4 — Credential Security:** Passwords must never be stored in plaintext; salted cryptographic hashing (e.g., `bcrypt`) is required.
- **BR-05.5 — Token Authorization:** All event management APIs must verify the JWT signature and `host` role before executing actions.
- **BR-05.6 — Account Status & Revocation:** Suspended accounts cannot initiate new sessions; active sessions are immediately invalidated via `session_revision` aligned with `UC12`.

##### 8. UI Prototype Mockups
- **`UC05_Host_Authentication` — Host Login & Registration Screens:** Host login page, Host registration page, invalid credentials warning, and locked account notice.  
  ![UC05 Prototype - Host Login](PA3_Doc/UC05/pic10.png)  
  ![UC05 Prototype - Host Registration](PA3_Doc/UC05/pic11.png)  
  ![UC05 Prototype - Invalid Credentials](PA3_Doc/UC05/pic12.png)  
  *Invalid login credentials state.*  
  ![UC05 Prototype - Account Locked](PA3_Doc/UC05/pic13.png)  
  *Locked Host account state after repeated failed login attempts.*

---

#### USE CASE UC06: EVENT MANAGEMENT DASHBOARD

##### 1. General Information
- **Use Case ID:** `UC06`
- **Use Case Name:** Event Management Dashboard
- **Primary Actor:** Event Host (`Host`)
- **Secondary Actor:** QR / Link Generator Service, Cloudinary CDN (for event cover uploads)
- **Brief Description:** Enables Hosts to create new events, configure basic metadata and photobooth settings (layout, countdown timer, moderation mode), and generate unique QR codes / join links for attendees. The dashboard also displays the Host's event list and lifecycle management controls.

##### 2. Preconditions
1. The Host is logged in with a valid JWT Token (`UC05`).
2. The Host account is active (`is_active = True`).
3. The Host has access to the Event Management Dashboard.

##### 3. Postconditions
- **Success:** The new event is persisted in the database, linked to the Host, configured with photobooth parameters, and assigned a unique QR code and join link.
- **Failure:** No event is created if required fields are invalid or Backend persistence fails. The system displays validation errors while preserving form inputs where possible.

##### 4. Basic Flow
| Step | Actor (`Host`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Host logs in and opens the **Event Management Dashboard**. | System verifies Host permissions and renders the Dashboard with existing events and a create event button. |
| 2 | Host clicks **"Create New Event" ("Tạo sự kiện mới")**. | System displays the event creation form. |
| 3 | Host enters basic event details (Event Name, Date/Time, Cover Image, Guest Greeting). | System captures input values and updates the live event preview card. |
| 4 | Host configures photobooth behavior (allowed layout `1x4` / `2x2`, countdown `3s` / `5s`, moderation mode). | System records configuration options and displays a setup summary. |
| 5 | Host reviews details and clicks **"Create Event" ("Tạo sự kiện")**. | Backend validates inputs, creates the Event record, binds it to the Host, and persists settings. |
| 6 | Host waits for event initialization. | System generates a unique join link and scannable QR code for the event. |
| 7 | Host views the newly created event summary. | Dashboard displays event info, `Active` status, QR code, and join link. |
| 8 | Host copies the link or downloads/displays the QR code at the venue. | System provides the QR code / link for Guests to use in `UC01`. |

##### 5. Alternative Flows
- **A1 — Host edits event details:**
  1. From the Dashboard, the Host selects an existing event and clicks **"Edit" ("Chỉnh sửa")**.
  2. The system displays current event metadata and configuration.
  3. The Host updates permitted fields and clicks **"Save Changes" ("Lưu thay đổi")**.
  4. The system validates and updates the event record.
- **A2 — Host closes the event photobooth:**
  1. The Host selects an active event and clicks **"Close Photobooth" ("Đóng buồng chụp")**.
  2. The system prompts for confirmation.
  3. Upon confirmation, the system updates event status to `Locked`.
  4. New Guests can no longer start capture sessions; visitors may be directed to the public album if enabled.
- **A3 — Host views event activity metrics:**
  1. The Host selects an event on the Dashboard.
  2. The system displays summary metrics (total photos, guest count, storage status).
- **A4 — Host saves event configuration as Draft:**
  1. The Host saves an event in an inactive/draft state (if enabled).
  2. The system persists the event without permitting Guest joins until activated.

##### 6. Exception Flows
- **E1 — Invalid event creation form data:**
  1. Host submits missing required fields or invalid formats.
  2. The system rejects creation, highlights invalid fields, and displays corrective messages.
- **E2 — Unauthorized event access:**
  1. A Host attempts to access or modify an event owned by another Host.
  2. Backend checks event ownership and rejects the request (`403 Forbidden`).
- **E3 — QR / Link generation error:**
  1. The event is saved, but QR generation fails.
  2. The system reports the error and allows regenerating the QR / link without duplicating the event.
- **E4 — Backend connection error while saving:**
  1. Backend cannot be reached or fails to persist the request.
  2. The system informs the Host and allows retrying once connectivity is restored.

##### 7. Business Rules
- **BR-06.1 — Creation Permission:** Only authenticated, active Hosts may create and manage events.
- **BR-06.2 — Event Ownership:** Hosts may only edit, configure, or close events they own.
- **BR-06.3 — Booth Configuration:** Events support `1x4` or `2x2` layouts and `3s` or `5s` countdown timers.
- **BR-06.4 — Moderation Mode:** Hosts can choose between Auto-Approve or Strict Pre-Moderation (`is_moderated`).
- **BR-06.5 — Unique Join Identifier:** Every event must have a unique QR code / join link resolving to that specific event.
- **BR-06.6 — Lifecycle States:** Only `Active` events accept new Guest capture sessions; `Locked` or `Archived` events block new captures.

##### 8. UI Prototype Mockups
- **`UC06_Event_Management_Dashboard` — Event Management Dashboard:** Host's event cards, status badges, summary metrics, and Open/Edit/Close actions.  
  ![UC06 Prototype - Event Management Dashboard](PA3_Doc/UC06/pic14.png)
- **`UC06_Create_Event` — Event Creation & Configuration Screen:** Event info form, layout/timer/moderation controls, live preview, and post-creation QR/link confirmation.  
  ![UC06 Prototype - Create Event Form](PA3_Doc/UC06/pic15.png)  
  ![UC06 Prototype - Event Created Success](PA3_Doc/UC06/pic16.png)  
  *Event created successfully state showing join QR code and link.*

---

#### USE CASE UC07: LIVE PHOTO WALL & MODERATION CONSOLE

##### 1. General Information
- **Use Case ID:** `UC07`
- **Use Case Name:** Live Photo Wall & Moderation Console
- **Primary Actor:** Event Host (`Host`)
- **Secondary Actor:** Event Attendee (`Guest`), Venue Projector / LED Display, System Admin (`Admin`), Socket.IO / WebSocket Service, Cloudinary CDN
- **Brief Description:** Provides a dual-interface real-time solution for live events: (1) a **Host Real-Time Moderation Console** enabling Hosts to approve, hide, or reject incoming guest photostrips before or after public display; and (2) a **Venue Live Photo Wall** optimized for 16:9 projectors/LED screens that displays approved photos in chronological Masonry order alongside a scannable join QR code, updating instantaneously via WebSockets without page reloads.

##### 2. Preconditions
1. The Host is logged in and owns the target event (`UC05`, `UC06`).
2. The event is in `Active` status.
3. The Host has opened the Live Photo Wall URL on a projector-connected device.
4. Guests have submitted photos (or the Live Wall opens in an empty-ready state).
5. Network connectivity is active for WebSocket communication.

##### 3. Postconditions
- **Success — Display Photos:** Approved photos render on the Live Wall in real time.
- **Success — Approve Photo:** Photo status transitions to `approved`, broadcasting a WebSocket event to render it immediately on the Live Wall with a highlight animation.
- **Success — Hide / Reject Photo:** Photo status transitions to `rejected` or `hidden`, immediately removing it from the Live Wall and public Event Album across all connected clients within 500ms without refreshing.
- **Failure:** If WebSocket connectivity drops, the Live Wall displays a reconnecting indicator and auto-syncs the latest approved photos via REST API upon recovery.

##### 4. Basic Flow
| Step | Actor (`Host`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Host opens **"Live Photo Wall"** from the event Dashboard. | System verifies Host permissions, loads event details, and fetches eligible photos. |
| 2 | Host opens Live Wall on the projector/LED computer and enables fullscreen mode. | System renders the 16:9 Live Wall with a Masonry photo grid and a corner QR code ("Scan to Join"). |
| 3 | Guests complete and submit photostrips from the photobooth (`UC04`). | Backend stores photo metadata, uploads the image to Cloudinary, and routes it according to the event's moderation setting. |
| 4 | Host monitors the Moderation Console on their device. | System receives the new photo event and updates the moderation tabs (`Pending`, `Approved`, `Hidden / Rejected`). |
| 5 | Host selects a pending photostrip to inspect it. | System displays an enlarged preview with sender Nickname and timestamp. |
| 6 | Host clicks **"Approve" ("Phê duyệt")** for an appropriate photo. | Backend updates database status to `approved` and emits a `new_photo_approved` WebSocket event to the event room. |
| 7 | Host observes the Live Wall after approval. | Live Wall receives the WebSocket event, places the new strip at the lead position with a brief highlight border animation. |
| 8 | Host continues monitoring incoming submissions and slideshow rotation. | System maintains the real-time feed and rotates displayed highlights. |

##### 5. Alternative Flows
- **A1 — Strict Pre-Moderation Mode:**
  1. Host enabled `is_moderated = True` in `UC06`.
  2. Incoming guest photos are saved with `Pending` status and held in the Host's moderation queue without appearing on the public Live Wall.
  3. Host inspects and clicks **"Approve"**, triggering real-time broadcast to the Live Wall.
- **A2 — Auto-Approve Mode:**
  1. Host selected Auto-Approve in event configuration.
  2. Submitted photos are immediately marked `approved` and broadcast to the Live Wall.
  3. The Host can still hide any photo afterward if needed.
- **A3 — Host rejects a pending photo:**
  1. Host opens a `Pending` photo and clicks **"Hide / Reject" ("Ẩn / Từ chối")**.
  2. System sets status to `rejected` and keeps it off the public Live Wall.
- **A4 — Emergency removal of an already-approved photo from Live Wall:**
  1. Host spots an inappropriate photo currently visible on the Live Wall.
  2. Host clicks **"Hide Photo"** from the `Approved` tab.
  3. Backend updates the hidden/rejected flag and broadcasts `photo_removed` via WebSocket.
  4. The Live Wall removes the photo within 500ms without requiring a page refresh.

##### 6. Exception Flows
- **E1 — WebSocket disconnection on projector screen:**
  1. The Live Wall browser temporarily loses its Socket.IO / WebSocket connection.
  2. Live Wall displays a disconnection/reconnecting badge.
  3. Client `auto-reconnect` activates; once reconnected, it queries the REST API to resynchronize the latest approved photos.
- **E2 — Unauthorized access to Live Wall / Moderation Console:**
  1. A user attempts to open moderation controls for an event they do not own.
  2. Backend verifies ownership and rejects the request.
- **E3 — Image fails to load from Cloudinary:**
  1. Live Wall receives photo metadata but fails to download the image from Cloudinary.
  2. System renders a graceful placeholder without breaking the Masonry grid layout.
- **E4 — Photo status update fails:**
  1. Host clicks Approve/Hide, but Backend fails to update the database.
  2. System suppresses WebSocket broadcast, displays an error alert, and lets the Host retry.

##### 7. Business Rules
- **BR-07.1 — Public Display Eligibility:** Photos in `Pending`, `Rejected`, or `Hidden` states must never appear on the public Live Wall.
- **BR-07.2 — Pre-Moderation Gatekeeper:** When `is_moderated = True`, unapproved photos are strictly isolated from the public stream.
- **BR-07.3 — Real-Time Room Isolation:** WebSocket events (`new_photo_approved`, `photo_removed`) are scoped strictly to the specific event room.
- **BR-07.4 — Ownership Enforcement:** Only the event owner (Host) may moderate photos.
- **BR-07.5 — Auto-Reconnect & Sync:** The Live Wall must automatically recover from temporary venue network drops and resync via REST API.
- **BR-07.6 — Update Latency Target:** Newly approved photos target `< 2s` display latency under normal network conditions.
- **BR-07.7 — Emergency Takedown Latency:** Emergency photo removal must propagate to all connected Live Wall displays within `< 500ms`.

##### 8. UI Prototype Mockups
- **`UC07_Live_Photo_Wall` — Venue Live Wall Projector Display (16:9):** Event header, Masonry photo grid with highlighted newest photo, join QR code, and connection/slideshow status.  
  ![UC07 Prototype - Live Photo Wall Display](PA3_Doc/UC07/pic17.png)
- **`UC07_Host_Moderation_Console` — Host Real-Time Moderation Console:** Status tabs (`Pending`, `Approved`, `Hidden`), enlarged preview pane, sender metadata, and quick Approve / Hide actions.  
  ![UC07 Prototype - Host Moderation Console](PA3_Doc/UC07/pic18.png)  
  ![UC07 Prototype - Live Wall Reconnecting State](PA3_Doc/UC07/pic19.png)  
  *Simulated network disconnection / reconnecting state on the projector display.*

---

#### USE CASE UC08: EVENT ALBUM & BULK ZIP DOWNLOAD

##### 1. General Information
- **Use Case ID:** `UC08`
- **Use Case Name:** Event Album & Bulk ZIP Download
- **Primary Actor:** Event Attendee (`Guest`), Event Host (`Host`)
- **Secondary Actor:** Cloud Storage Service (Cloudinary), Zip Archival Service (`io.BytesIO`)
- **Brief Description:** Provides a centralized digital gallery for all approved photostrips captured during an event. Guests and Hosts can browse the collection, inspect individual strips at full resolution in a Lightbox Modal, download single high-resolution strips, and report community guideline violations. Additionally, authenticated **Event Hosts** can download the entire event album as a single `.zip` archive with one click.

##### 2. Preconditions
1. The event has been created and is ongoing or concluded.
2. At least one photostrip has been captured and approved (`status = 'approved'`).
3. The user accesses the Event Album via the event link or QR code (for Bulk ZIP export, the user must be authenticated as the event's `Host`).

##### 3. Postconditions
- **Success:** The user views full-resolution strips in the Lightbox, downloads an individual strip, submits a violation report to the Admin Moderation Queue (`UC12`), or—when authenticated as the `Host`—successfully downloads the complete event `.zip` archive.
- **Failure:** If archive generation times out or an image is temporarily unreachable, the system displays a clear error message and retry option.

##### 4. Basic Flow
| Step | Actor (`Guest / Host`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | User opens the Event Album link or scans the event QR code. | System navigates to the **Event Album** (`UC08_Guest_Album_View`), loads approved strips in a horizontal/grid feed, shows the event title, total photo count, and corner QR card. If the authenticated `Host` is viewing, the **"Download Full Album (ZIP)"** button is enabled. |
| 2 | User clicks a photostrip in the feed to view details. | System opens the **Lightbox Modal** (`UC08_Guest_Lightbox_Modal`) with a blurred backdrop, displaying the high-res strip, concise metadata (Uploader/Table, Photo ID/Booth), and action buttons. |
| 3 | User clicks **"Download This Photo" ("↓ Tải ảnh này")** inside the Lightbox. | System downloads the single strip directly to the user's device at print-ready resolution (`300 DPI`) without compressing the whole album. |
| 4 | (`Host` only) Closes the Lightbox (`✕`) and clicks **"Download Full Album (ZIP)" ("📦 Tải trọn bộ Album (ZIP)")** in the header. | System verifies `Host` ownership, retrieves all approved event strips from Cloudinary, and dynamically streams them into an in-memory `.zip` archive without writing temporary files to disk. |
| 5 | | System streams `Snapbooth_[Event_Name].zip` to the Host's browser and updates the album download counter. |

##### 5. Alternative Flows
- **Alt 2a — Report violating photo from Lightbox:**
  1. At Step 2 inside the Lightbox Modal, if a user spots sensitive, violent, offensive, or privacy-violating content, they click **"Report Violation" ("🚩 Báo cáo ảnh vi phạm")**.
  2. The system opens a report reason dialog.
  3. The user enters the reason and confirms submission.
  4. The system records the report, flags the strip, and routes it to the **Admin Reported Queue (`UC12`)** for urgent takedown review.
- **Alt 4a — Bulk ZIP download for large events (> 500 photos):**
  1. If the event exceeds 500 approved strips, the system offloads ZIP generation to a background worker queue to avoid blocking the main thread.
  2. The system displays a progress indicator and automatically starts the download when ready.

##### 6. Exception Flows
- **Exc 1a — No approved photos in event yet:**
  1. The event just started and has zero approved photos.
  2. The system displays *"No photos in this event yet. Be the first to snap!"* and disables the Bulk ZIP button.
- **Exc 4a — Network interruption during ZIP download:**
  1. The user's connection drops mid-download.
  2. The system supports HTTP Range Requests to resume downloading without regenerating the entire archive from scratch.

##### 7. Business Rules
- **BR-08.1 — Public Visibility Control:** Only photos with `status = 'approved'` appear in the public Event Album and are included in the ZIP export; pending or rejected/removed photos are strictly excluded.
- **BR-08.2 — Print-Quality Preservation (300 DPI):** Both single downloads and ZIP contents preserve lossless print-grade resolution (`1200x3600 px`, `300 DPI`).
- **BR-08.3 — Zero Local Disk Storage Policy:** ZIP archives must be streamed purely in RAM (`io.BytesIO` + `zipfile`) without writing temporary archives to server disk.
- **BR-08.4 — Host-Only Bulk ZIP Export:** Full-album `.zip` downloads are restricted strictly to the authenticated event `Host` to prevent server RAM/bandwidth exhaustion from concurrent guest requests; `Guest` users may only download individual strips via the Lightbox Modal.

##### 8. UI Prototype Mockups
- **`UC08_Guest_Album_View` — Event Album Gallery View:** Light theme horizontal/grid photostrip feed, dedicated "Scan to Join" QR card, and "Download Full Album (ZIP)" header button.  
  ![UC08 Prototype - Guest Album View](PA3_Doc/UC08/UC08_Guest_Album_View.png)
- **`UC08_Guest_Lightbox_Modal` — Photo Detail Lightbox & Report Modal:** Enlarged photostrip view with uploader/booth metadata, single photo download button, and community violation report button.  
  ![UC08 Prototype - Guest Lightbox Modal](PA3_Doc/UC08/UC08_Guest_Lightbox_Modal.png)

---

#### USE CASE UC09: AI CONCEPT ADVISOR BAR

##### 1. General Information
- **Use Case ID:** `UC09`
- **Use Case Name:** AI Concept Advisor Bar
- **Primary Actor:** Event Attendee (`Guest`)
- **Secondary Actor:** Groq AI API Service (Llama 3 LLM)
- **Brief Description:** Provides an intelligent styling assistant embedded inside the Photo Editor's Sticker panel (`UC03`). Users simply describe their event vibe in natural language (Vietnamese or English) or select quick theme chips; the system extracts structured aesthetic tags, matches them against asset metadata, and automatically recommends harmonious stickers, frames, and color filters while strictly excluding 100% of `"Others"`-tagged assets.

##### 2. Preconditions
1. The user has finished capturing photos and is inside the Photo Editor (`UC03`).
2. The user selects the **"Stickers"** tab and switches to **"AI Magic"** mode.

##### 3. Postconditions
- **Success:** Recommended theme-matched stickers and accessories appear directly in the sticker tray, ready to be clicked and placed onto the photostrip canvas.
- **Failure:** If the AI connection fails or times out, the system gracefully falls back to manual sticker browsing or popular default stickers without interrupting photo editing.

##### 4. Basic Flow
| Step | Actor (`Guest`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | User opens the Sticker menu and clicks the **"✨ AI Magic"** tab. | System renders the AI Concept Advisor bar in **State 1** with a prompt input (*"Tell us about your event so SnapBooth can find matching stickers"*) and quick theme chips (`#Graduation`, `#Wedding`, `#Birthday`, `#Retro 90s`). |
| 2 | User enters a natural language prompt (e.g., *"Fun and youthful university graduation gala"*) or clicks a quick chip, then clicks **"Recommend for Me"**. | System constructs a structured extraction prompt and sends a single-shot request to Llama 3 via the Groq API. |
| 3 | | Llama 3 processes the request in `< 1.5 seconds` and returns structured JSON tags: `theme: ["graduation"]`, `mood: ["fun", "youth"]`, `color: ["bright"]`. |
| 4 | | Backend executes a PostgreSQL GIN-indexed query on `assets.tags`, filtering matching stickers while strictly **excluding 100% of `"Others"`-tagged assets**: `~Asset.tags['theme'].contains(['Others'])`. |
| 5 | | System transitions to **State 2**: collapses quick-pick chips, displays the active prompt, and populates the tray with graduation-themed sticker recommendations. |
| 6 | User clicks recommended stickers. | Stickers are inserted onto the Canvas for freehand dragging, resizing, and rotation. |

##### 5. Alternative Flows
- **Alt 2a — Client-Side Tag Refinement without re-calling AI:**
  1. The user clicks a secondary tag chip (e.g., `#retro`) displayed alongside the results.
  2. The system re-filters matching assets directly from the database/client cache using that tag **without invoking the Groq API again**, saving latency and token quota.

##### 6. Exception Flows
- **Exc 2a — Groq API timeout (> 3 seconds) or network failure:**
  1. The Groq API request times out or returns HTTP `5xx`.
  2. The system triggers automatic fallback: displays a subtle notice (*"AI assistant is busy. Showing our most popular stickers for you"*) and loads trending default assets.
- **Exc 4a — No exact asset match for an unusual prompt:**
  1. The user enters an overly niche description with no matching database tags.
  2. The system loads versatile multi-purpose celebration/party stickers (`Party/Celebration`) so the tray is never empty.

##### 7. Business Rules
- **BR-09.1 — Strict 100% Exclusion of `"Others"` Category:** AI recommendations must NEVER include any asset tagged with `theme: ["Others"]` due to lack of semantic styling context.
- **BR-09.2 — Cost-Optimized Single-Shot Extraction:** The LLM performs only a single inference call per query to convert natural language into JSON tags; all subsequent ranking, filtering, and swapping are handled deterministically by the Backend and Client at zero marginal AI cost.

##### 8. UI Prototype Mockups
- **`UC09_AI_Concept_Advisor_State1` — Initial Prompt & Quick Chips (State 1):** Embedded in the Stickers drawer with guiding placeholder text and quick-select theme chips.  
  ![UC09 Prototype - State 1 Initial Prompt](PA3_Doc/UC09/UC09_AI_Concept_Advisor_State1.png)
- **`UC09_AI_Concept_Advisor_State2` — Active Sticker Recommendations (State 2):** Collapses chips, shows active prompt, and displays matched sticker picks.  
  ![UC09 Prototype - State 2 Active Results](PA3_Doc/UC09/UC09_AI_Concept_Advisor_State2.png)

---

#### USE CASE UC10: HOST REAL-TIME MODERATION & VENUE LIVE WALL

##### 1. General Information
- **Use Case ID:** `UC10`
- **Use Case Name:** Host Real-Time Moderation & Venue Live Wall Display
- **Primary Actor:** Event Host (`Host`)
- **Secondary Actor:** Event Attendee (`Guest`), System Admin (`System Admin`)
- **Brief Description:** Provides a dual solution for Hosts during live events: (1) a Real-Time Moderation Dashboard allowing Hosts to approve or hide/reject guest photostrips before public display; and (2) a Venue Live Wall stage display with a light, projector/LED-optimized layout displaying the newest photostrip stream chronologically with an integrated join QR code.

##### 2. Preconditions
1. The event is active and the Host has enabled content moderation (`is_moderated = True`).
2. The venue projector/LED screen is connected and open to the event's Live Wall URL.
3. Guests have submitted photostrips from the photobooth.

##### 3. Postconditions
- **Success — Approved:** Photo status updates to `status = 'approved'`, broadcasting a real-time WebSocket signal to render the photo immediately on the Live Wall with a highlight effect.
- **Success — Rejected / Removed:** Photo status updates to `status = 'rejected'` or `is_deleted = True`, disappearing immediately from the Live Wall and Event Album across all connected clients without page refresh.

##### 4. Basic Flow
| Step | Actor (`Host`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Host opens the event photo moderation page on the Host Dashboard. | System displays **Host Real-Time Moderation** (`UC10_Host_RealTime_Moderation`) showing `Pending`, `Approved`, and `Hidden` photo lists. |
| 2 | Host clicks a pending photostrip to inspect its quality. | System renders an enlarged preview with uploader/table metadata, timestamp, and two actions: **"Approve"** and **"Hide / Reject"**. |
| 3 | Host clicks **"Approve" ("Phê duyệt")**. | System updates database `status = 'approved'`. |
| 4 | | System broadcasts WebSocket event `new_photo_approved` to the event room. |
| 5 | | Venue **Live Wall Display** (`UC10_Live_Wall_Display`) receives the event and inserts the new strip at the first position with the largest highlight card and border effect. |
| 6 | Host clicks **"Live Wall Screen"** on the toolbar to launch fullscreen venue projection. | System opens the bright, elegant Live Wall layout with horizontal photo rows and a fixed corner QR code ("Scan to Join"). |

##### 5. Alternative Flows
- **Alt 3a — Reject inappropriate photo:**
  1. At Step 3, if the photo is blurry or violates event guidelines, the Host clicks **"Hide / Reject"**.
  2. The system sets `status = 'rejected'`, logs the reason, and excludes the photo from the live stream.
- **Alt 5a — Emergency removal of an approved photo on Live Wall:**
  1. An already-approved photo is later found to be inappropriate.
  2. The Host clicks **"Hide Photo"** directly inside the `Approved` tab.
  3. The system emits WebSocket event `photo_removed`; the venue Live Wall removes the photo within 500ms **without pressing F5**.

##### 6. Exception Flows
- **Exc 4a — Venue WebSocket disconnection:**
  1. The Live Wall projector browser temporarily loses network connection.
  2. Socket.IO `auto-reconnect` triggers automatically; once restored, the screen resynchronizes the latest approved photo list from the REST API.

##### 7. Business Rules
- **BR-10.1 — Real-Time Safety Gate:** When `is_moderated = True`, unapproved photos must never leak onto the public Live Wall.
- **BR-10.2 — Sub-500ms Emergency Takedown:** Emergency photo removal must propagate to all live displays with `< 500ms` latency to prevent sensitive content on stage.

##### 8. UI Prototype Mockups
- **`UC10_Host_RealTime_Moderation` — Host Real-Time Moderation Console:** Clean interface with status-categorized photo lists, enlarged inspection view, and quick Approve / Hide actions.  
  ![UC10 Prototype - Host Real-Time Moderation](PA3_Doc/UC10/UC10_Host_RealTime_Moderation.png)
- **`UC10_Live_Wall_Display` — Venue Live Wall Stage Display:** Light elegant UI, horizontal photo stream highlighting the newest strip, and fixed join QR code.  
  ![UC10 Prototype - Venue Live Wall Display](PA3_Doc/UC10/UC10_Live_Wall_Display.png)

---

#### USE CASE UC11: ASSET & STICKER LIBRARY

##### 1. General Information
- **Use Case ID:** `UC11`
- **Use Case Name:** Asset & Sticker Library
- **Primary Actor:** Event Host (`Host`), System Administrator (`System Admin`) / Authorized Asset Manager
- **Secondary Actor:** Cloudinary CDN, Photo Strip Editor (`UC03`), AI Concept Advisor (`UC09`)
- **Brief Description:** Provides a centralized management portal for SnapBooth's visual assets, including photostrip frames and stickers. Authorized managers can browse the library, upload new assets via drag-and-drop or file picker, and assign structured metadata tags (`Theme`, `Mood`, `Color`) so assets can be filtered in the Photo Editor (`UC03`) and recommended by the AI Concept Advisor (`UC09`).

##### 2. Preconditions
1. The manager is logged in with permissions to access the Asset Library.
2. The manager is on the Dashboard or Asset Management screen.
3. Backend and Cloudinary CDN connections are available when uploading.

##### 3. Postconditions
- **Success — Upload:** The asset file is uploaded to Cloudinary CDN; its URL and metadata tags are persisted in the database for immediate use.
- **Success — Browse:** The manager views the asset catalog and assigned metadata.
- **Failure:** Invalid or failed uploads are not added to the active library; an error message is shown so the manager can retry.

##### 4. Basic Flow
| Step | Actor (`Host / Asset Manager`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Manager opens **"Asset & Sticker Library"** from the Dashboard. | System verifies permissions and renders the existing asset library. |
| 2 | Manager selects the asset type to manage (`Frame` or `Sticker`). | System filters and displays assets of that type along with their metadata. |
| 3 | Manager clicks **"Upload Asset"** or drags and drops a file into the dropzone. | System accepts the selected file and prepares it for upload. |
| 4 | Manager enters the asset name/description and assigns metadata (`Theme`, `Mood`, `Color`). | System displays the metadata form and a file preview. |
| 5 | Manager verifies inputs and clicks **"Upload"**. | Frontend sends the multipart file and metadata to the Backend. |
| 6 | Manager waits for upload completion. | Backend validates the file (`PNG`, `JPG`, `WEBP`, max `5MB`), uploads it to Cloudinary CDN, and receives the CDN URL. |
| 7 | Manager receives upload confirmation. | Backend stores the metadata and Cloudinary URL in PostgreSQL, notifies success, and adds the asset to the library. |
| 8 | Manager returns to the asset catalog. | System displays the newly added asset with its thumbnail and metadata tags. |

##### 5. Alternative Flows
- **A1 — Batch upload multiple assets:**
  1. Manager selects or drags multiple files into the upload dropzone (if supported).
  2. System lists queued files, applies per-file or shared metadata, and shows per-file upload status.
- **A2 — Filter library by metadata:**
  1. Manager opens the library filter controls (`Theme`, `Mood`, `Color`, or asset type).
  2. System updates the grid to show only matching assets.
- **A3 — Preview an asset:**
  1. Manager clicks an asset card to inspect it.
  2. System displays a larger preview with saved metadata tags.

##### 6. Exception Flows
- **E1 — Unsupported file format or oversized file:**
  1. Manager selects a non-image file or a file exceeding `5MB`.
  2. Frontend/Backend rejects the file and prompts selecting a valid `PNG`, `JPG`, or `WEBP` image.
- **E2 — Cloudinary upload failure:**
  1. Backend cannot upload the file due to network or Cloudinary service errors.
  2. System aborts database insertion, reports upload failure, and allows retrying.
- **E3 — Missing or invalid required metadata:**
  1. Manager submits incomplete metadata fields.
  2. System highlights missing fields and prevents saving until corrected.
- **E4 — Database metadata persistence failure:**
  1. File reached Cloudinary, but Backend failed to save the metadata record.
  2. System logs the error for cleanup and prevents orphaned assets from appearing in the catalog.

##### 7. Business Rules
- **BR-11.1 — Asset Categorization:** Every asset must be typed as at least `Frame` or `Sticker`.
- **BR-11.2 — Search & AI Metadata:** Assets require `Theme`, `Mood`, and `Color` metadata tags for Photo Editor filtering and AI matching.
- **BR-11.3 — Cloud Media Storage:** Image binaries are stored exclusively on Cloudinary CDN; PostgreSQL stores only metadata and CDN URLs.
- **BR-11.4 — Data Consistency:** Only assets with both a successful Cloudinary upload and valid metadata record become active in the catalog.
- **BR-11.5 — Editor Integration:** Valid assets are immediately available in `UC03`.
- **BR-11.6 — AI Advisor Filtering:** Assets tagged under `Others` are excluded from AI Concept Advisor (`UC09`) recommendations.

##### 8. UI Prototype Mockups
- **`UC11_Asset_Sticker_Library` — Asset & Sticker Library Grid:** Catalog of frames/stickers with thumbnails, type tabs, and Theme/Mood/Color metadata filters.  
  ![UC11 Prototype - Asset Library Overview](PA3_Doc/UC11/pic20.png)  
  ![UC11 Prototype - Asset Library Filtered](PA3_Doc/UC11/pic21.png)  
  *Filtering assets and stickers by metadata criteria.*
- **`UC11_Upload_Asset` — Upload Asset Screen:** Drag-and-drop upload zone, file preview, Frame/Sticker selector, Theme/Mood/Color dropdowns, and upload confirmation.  
  ![UC11 Prototype - Upload Asset Form](PA3_Doc/UC11/pic22.png)  
  ![UC11 Prototype - Upload Asset Success](PA3_Doc/UC11/pic23.png)  
  *Successful asset upload state.*

---

#### USE CASE UC12: SYSTEM ADMIN GOVERNANCE

##### 1. General Information
- **Use Case ID:** `UC12`
- **Use Case Name:** System Admin Governance
- **Primary Actor:** System Administrator (`System Admin`)
- **Secondary Actor:** Event Host (`Host`), Event Attendee (`Guest`)
- **Brief Description:** The top-level governance and operations center for the SnapBooth platform. Allows System Administrators to monitor overall platform health and live events (`Live Events Monitor`), manage Host account lifecycles (search, activate, suspend/ban), and review community violation reports submitted from Event Albums (`UC08`) to execute immediate universal takedowns across the platform.

##### 2. Preconditions
1. The user is logged in as a System Administrator with a valid JWT Token carrying `role = 'admin'`.

##### 3. Postconditions
- **Success:** Operational telemetry is displayed accurately; Host account suspension takes effect immediately (instant session revocation); violating photos are permanently removed from all Event Albums and Live Walls across the platform.
- **Failure:** Non-admin users attempting access are blocked with `403 Forbidden`.

##### 4. Basic Flow
| Step | Actor (`System Admin`) | System Response (`SnapBooth`) |
|:---:|---|---|
| 1 | Admin logs in and navigates to the Admin Overview Dashboard. | System verifies `role = 'admin'` and renders **System Admin Governance** (`UC12_System_Admin_Governance`) with 4 Telemetry cards (Total Hosts, Live Events, Total Photos, Pending Reports), a Live Events Monitor table, and content safety status. |
| 2 | Admin clicks **"Host Management" ("Quản lý Host")** in the left navigation bar. | System opens **Host Account Management** with status filters (*All*, *Active*, *Banned*), search bar, and Host table (Name, Email, Join Date, Event Count, Status). |
| 3 | Admin clicks **"Suspend Account" ("Khóa tài khoản")** on a violating Host. | System displays the **Suspend Host Confirmation Modal** summarizing Host identity and requiring a suspension reason/note. |
| 4 | Admin enters the reason and clicks **"Confirm Suspend & Revoke Access"**. | System sets `is_active = False` and increments `session_revision` in the database, immediately invalidating all active JWT Tokens for that Host and updating status to `Banned`. |
| 5 | Admin clicks **"Reports" ("Báo cáo")** in the left navigation bar. | System opens the **Reported Content Queue** (`UC12_Admin_Reported_Queue`), listing photos flagged by guests via the Report button in `UC08`, categorized by status (*Pending*, *Removed*, *Dismissed*). |
| 6 | Admin selects a reported photo to inspect details. | System displays the enlarged photostrip, guest complaint text, event name, and responsible Host. |
| 7 | Admin clicks **"🚨 Takedown Photo" ("Gỡ ảnh vi phạm")**. | System forcibly removes the photo from the Event Album (`UC08`), Live Wall (`UC10`), and deletes/revokes it from cloud storage immediately. |

##### 5. Alternative Flows
- **Alt 4a — Reactivate a suspended Host account:**
  1. On Host Management, for a `Banned` account, Admin clicks **"Unban" ("Mở khóa")**.
  2. System sets `is_active = True`, restoring login and event creation capabilities.
- **Alt 7a — Dismiss an invalid violation report:**
  1. At Step 6 in the Reported Queue, Admin inspects the photo and determines it complies with guidelines.
  2. Admin clicks **"Dismiss Report" ("Bác bỏ báo cáo")**.
  3. The report moves to *Dismissed* and the photo remains publicly visible.

##### 6. Exception Flows
- **Exc 1a — Unauthorized access attempt (Access Denied):**
  1. A `Host` or `Guest` attempts to access `/admin/*` routes.
  2. System blocks access with HTTP `403 Forbidden` and displays *"Administrator privileges required to access this resource."*
- **Exc 4a — Admin attempts self-suspension:**
  1. An Admin tries to suspend their own currently logged-in account.
  2. System blocks the action with a warning: *"You cannot suspend your own administrator account."*

##### 7. Business Rules
- **BR-12.1 — Immediate Session Revocation:** When a Host is suspended (`is_active = False`), JWT validation against `session_revision` must immediately reject all subsequent API requests from that Host without waiting for natural token expiration.
- **BR-12.2 — Universal Takedown Authority:** Admin photo takedowns apply globally across all events, overriding local Host moderation decisions to ensure platform-wide safety and compliance.

##### 8. UI Prototype Mockups
- **`UC12_System_Admin_Governance` — Admin System Overview Dashboard:** Central telemetry cards, Live Events Monitor, content safety gauge, and quick admin shortcuts.  
  ![UC12 Prototype - Admin System Overview](PA3_Doc/UC12/UC12_System_Admin_Governance.png)
- **`UC12_Admin_Reported_Queue` — Reported Content Moderation Queue:** Workspace for reviewing flagged photostrips reported from `UC08`, inspecting full-size previews, and executing immediate takedowns.  
  ![UC12 Prototype - Admin Reported Queue](PA3_Doc/UC12/UC12_Admin_Reported_Queue.png)

---

## E - Implement 1 Functional Group using Spec Kit

**Performed by:** Nguyễn Minh Hoàng, Trần Quang Minh | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Nguyễn Minh Hoàng, Trần Quang Minh

- Everything is submitted in the zip folder

---

## F - AI Usage Report and Weekly Report

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Weekly Report (Sprint 3)

All Sprint 3 project activities—including the revised Project Plan & Vision Document, Use-Case modeling & specifications, UI prototyping, Spec Kit full-stack implementation, and QA verification—were tracked on our Atlassian Jira Scrum Board at [phamlamquyen1707.atlassian.net](https://phamlamquyen1707.atlassian.net). Full meeting minutes for Sprint Planning, Weekly Scrum Meetings 1 & 2, and Sprint Review are documented in [`weekly_report_PA3.md`](weekly_report_PA3.md).

#### 1.1. Jira Scrum Board (Sprint 3)

![Jira Scrum Board - Sprint 3](./PA3_Doc/jira_board.png)

*Figure 1. SnapBooth Sprint 3 Active Scrum Board showing task distribution across To Do, In Progress, and Done.*

#### 1.2. Jira Product Backlog — Sprint 3 Progress & Task Assignments

![Jira Product Backlog - Sprint 3 (Part 1)](./PA3_Doc/jira_backlog_1.png)

*Figure 2. SnapBooth Sprint 3 Backlog showing foundational coding, revised plan/vision, and Use-Case specification tasks.*

![Jira Product Backlog - Sprint 3 (Part 2)](./PA3_Doc/jira_backlog_2.png)

*Figure 3. SnapBooth Sprint 3 Backlog showing UI prototype tasks, QA verification, demo video, and sprint ceremony items.*

### 2. AI Usage Report

##### Evidence 1: Document Structure & Content Review Against Requirements
- **User / Member:** Phạm Nguyễn Thanh Tùng (Project Manager)
- **Usage:** AI was used to review the structure and content of the Use-Case Specification documents against PA3 assignment requirements.

![AI Usage - Document Structure & Content Review](./PA3_Doc/Tung_AI.png)


