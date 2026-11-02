# PA2-2026 — SnapBooth

**CS300 / CSC13002 — Introduction to Software Engineering**\
**Project Assignment 2 (PA2-2026)**\
**Team:** Group 03\
**Project:** SnapBooth

---

## Contents

- [A - Project Plan](#a---project-plan)
  - [1. Introduction](#1-introduction)
  - [2. Project Overview](#2-project-overview)
  - [3. Project Organization](#3-project-organization)
  - [4. Project Plan](#4-project-plan)
- [B - Vision Document](#b---vision-document)
  - [1. Introduction](#1-introduction-1)
  - [2. Positioning](#2-positioning)
  - [3. Stakeholder and User Descriptions](#3-stakeholder-and-user-descriptions)
  - [4. Product Overview](#4-product-overview)
  - [5. Product Features](#5-product-features)
  - [6. Non-Functional Requirements](#6-non-functional-requirements)
- [C - Spec Kit Initialization](#c---spec-kit-initialization)
- [D - AI Usage Report and Weekly Report](#d---ai-usage-report-and-weekly-report)
  - [1. Jira Task Management Evidence (Sprint 2)](#1-jira-task-management-evidence-sprint-2)
  - [2. AI Usage Report](#2-ai-usage-report)
  - [3. Weekly Scrum Meetings & Retrospective](#3-weekly-scrum-meetings--retrospective)

---

## A - Project Plan

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Trần Quang Minh, Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng, Nguyễn Minh Hoàng, Phạm Lâm Quyền

### 1. Introduction

SnapBooth is an event-tailored, browser-based digital photobooth and collaborative album platform engineered for modern gatherings such as weddings, birthday celebrations, corporate events, and university festivals. Traditional event photography solutions often suffer from steep friction: physical photobooth kiosks require costly equipment and physical queues, while conventional digital photo aggregators fail to capture the playful, spontaneous aesthetic of instant photobooth strips and personalized sticker decorations.

SnapBooth bridges this gap by delivering a lightweight, zero-installation web application accessible directly through modern mobile, tablet, and desktop web browsers. By simply scanning a dynamically generated event QR code, attendees join an active event session in seconds, access an in-browser camera studio equipped with automated countdown and burst capture capabilities, decorate their snapshots with custom frames, filters, and interactive stickers on a canvas editor, and instantly contribute high-resolution strips to a centralized, host-moderated live event gallery.

To overcome creative indecision ("design paralysis") during fast-paced events, SnapBooth integrates an **AI Concept Advisor** powered by a single-shot intent extraction pipeline (via the Groq API) coupled with an in-house backend scoring engine, providing prompt-driven theme, frame, and sticker recommendations without costly multi-turn conversational overhead.

This Project Plan serves as the foundational engineering roadmap for SnapBooth across the entire semester. Adopting the Scrum agile methodology, the document outlines project goals, scope boundaries, technical assumptions, team structure, risk management protocols, a multi-stage software build strategy, and detailed sprint schedules mapping directly to course milestones (PA1 through PA5).

---

### 2. Project Overview

#### 2.1. Project Goals

The overarching objective of the SnapBooth project is to engineer an enterprise-grade, responsive, and engaging digital photobooth solution that eliminates physical kiosk bottlenecks while preserving the tactile charm of photobooth strips. Specific measurable goals include:

1. **Frictionless Event Onboarding:** Enable attendees to transition from QR code scan to live camera capture within under 5 seconds, requiring zero native app downloads or mandatory account registrations.
2. **Interactive Photobooth Simulation:** Deliver an authentic in-browser photobooth experience featuring synchronized multi-shot burst capture, audible/visual countdown timers, real-time mirror previews, individual frame retakes, and multi-photo strip rendering (e.g., 1x4 strip, 2x2 grid).
3. **Rich Canvas Customization:** Provide a responsive, high-performance HTML5 canvas editor supporting multi-touch manipulation (drag, pinch-to-resize, rotation) of thematic stickers, decorative frames, text captions, and color grading filters.
4. **Centralized & Moderated Album Aggregation:** Establish a real-time event album with automated masonry layout rendering, live slideshow wall mode for venue projectors, high-resolution downloads, and granular host moderation controls (instant approve/reject/hide).
5. **Cost-Effective AI Assistance:** Implement the AI Concept Advisor using lightweight structured intent extraction over LLM APIs, keeping execution latency under 1.5 seconds and per-request cost near zero while offering interactive tag refinement directly in the UI.
6. **Agile Engineering Rigor:** Fully integrate specification-driven development using Spec Kit to enforce traceability from functional specifications and use cases down to code implementation and test verification.

#### 2.2. Project Scope

The project scope encompasses 10 functional groups alongside the AI feature, structured into clear system boundaries:

##### In-Scope:
- **Authentication & Role-Based Access Control:** Email/password credentials and OAuth authentication for Hosts and Admins; session-token-based temporary Guest identity.
- **Session & Event Management:** Host creation, configuration (countdown delays, allowed layouts, event duration, moderation rules), and lifecycle management (active, locked, archived) of event photobooths.
- **Frictionless Guest Access:** Unique QR code and short alphanumeric passcode generation, QR scanning redirection, and guest profile nickname assignment.
- **Camera Capture Engine:** Browser `getUserMedia` integration, hardware webcam access, aspect ratio harmonization, mirror toggle, 3s/5s/10s countdown timers, burst capture sequencing, and per-shot retake workflows.
- **Layout & Strip Compositor:** Pre-configured strip templates (1x4, 2x2, polaroid style) and backend/client-side composition into standardized export resolutions.
- **Interactive Photo Canvas Editor:** Layer-based canvas manipulation (Fabric.js / HTML5 Canvas), sticker placement, custom typography, freehand drawing, and image filter presets.
- **Asset Library Management:** Administrative and host uploading of themed asset packs (frames, stickers, overlays) with structured metadata tagging (occasion, style, mood, color palette).
- **Shared Album & Live Photo Wall:** Real-time synchronized gallery view, masonry layout, slideshow presentation view for external projectors, and host photo moderation dashboard.
- **Export & Social Distribution:** Client-side high-resolution rendering (PNG/JPEG), batch ZIP download for hosts, dynamic social media preview tags (OpenGraph metadata), and direct link sharing.
- **Platform Administration & Telemetry:** Super-admin dashboard for user moderation, reported content takedown, audit logging, and system health metrics.
- **AI Concept Advisor:** Natural language prompt analysis via Groq API to extract structured aesthetic tags, matched against asset metadata via backend ranking algorithms.

##### Out-of-Scope (Deferred beyond semester release):
- Native mobile application builds (iOS IPA / Android APK) distributed via app stores; replaced with responsive Progressive Web App (PWA) web standards.
- Physical kiosk hardware integration (coin acceptors, commercial thermal dye-sublimation printer hardware drivers, motorized flash units).
- Payment processing gateways and commercial billing tiers (the semester build operates as a free educational/community platform).
- Compute-intensive generative AI image modification (such as in-painting, background replacement, or deep diffusion generation) to ensure low latency and zero GPU hosting costs.

#### 2.3. Deliverables

Across the 5 academic sprint cycles, the team will produce and submit the following official project deliverables:

| Deliverable ID | Deliverable Title | Associated Sprint | Description |
|---|---|---|---|
| **DEL-01** | Project Proposal & Survey | Sprint 1 (PA1) | Core concept proposal, market analysis of existing apps (PhotoXinhh, Kululu), team contract, and development tool setup. |
| **DEL-02** | Initial Project Plan | Sprint 2 (PA2) | Project organization, risk analysis, Scrum schedule, build roadmap, and detailed Sprint 2 task allocation. |
| **DEL-03** | Initial Vision Document | Sprint 2 (PA2) | Problem positioning statements, stakeholder profiles, refined feature specifications, and non-functional requirements. |
| **DEL-04** | Spec Kit Setup & Training | Sprint 2 (PA2) | Repository initialization with Spec Kit, generation of `constitution.md`, and recorded team training logs. |
| **DEL-05** | Revised Plan & Vision | Sprint 3 (PA3) | Updated planning and vision artifacts addressing teaching assistant (TA) feedback, accompanied by a cumulative `Changes.md`. |
| **DEL-06** | Use-Case Model & Specs | Sprint 3 (PA3) | Comprehensive Mermaid use-case diagrams, formal use-case specifications (preconditions, basic/alternative flows, postconditions), and UI prototypes for each use case. |
| **DEL-07** | Spec Kit FG1 Implementation | Sprint 3 (PA3) | Full-stack end-to-end implementation of 1 functional group (Camera Capture & Core Session Access), source code, and narrated video demonstration. |
| **DEL-08** | Architecture & Deployment Design | Sprint 4 (PA4) | C4 Model architecture diagrams (Level 1 System Context, Level 2 Container, Level 3 Component) and Deployment infrastructure mapping in Mermaid format. |
| **DEL-09** | Spec Kit FG2 & FG3 Implementation | Sprint 4 (PA4) | Full-stack implementation of 2 additional functional groups (Photo Canvas Editor and Event Album / Photo Wall) driven by Spec Kit, with video demo. |
| **DEL-10** | Test Plan & Functional Test Cases | Sprint 5 (PA5) | Comprehensive test plan, at least 50 detailed functional test cases across 5 use cases (including AI validation), and defect bug reports. |
| **DEL-11** | Final Integrated Product & Live Demo | Sprint 5 (PA5) | Fully functional SnapBooth release featuring all 10 functional groups and AI advisor; 15-minute live oral team demonstration. |
| **DEL-12** | Reflective Report & Final Archive | Sprint 5 (PA5) | Team retrospective, Spec Kit evaluation, AI tool impact reflection, SDLC feedback, and consolidated project archive (`PA5-Group03.zip`). |

#### 2.4. Project Assumptions and Dependencies

##### Assumptions:

- **Client & Device Capabilities:**
  - **Browser Standards:** End-user client devices (smartphones, tablets, laptops) run modern standards-compliant web browsers (Chromium >= 110, iOS Safari >= 16, Firefox >= 115) supporting WebRTC `navigator.mediaDevices.getUserMedia`, HTML5 `<canvas>` / Fabric.js (v6), Socket.io client (v3/v4), and the Web Share API.
  - **HTTPS & Camera Security:** In accordance with modern browser security policies, camera access via WebRTC strictly requires a secure context (HTTPS) on mobile and remote devices (except on `localhost`). Deployments (e.g., Vercel/Netlify) and local testing tunnels (e.g., ngrok) must provide valid SSL/TLS certificates.
  - **Mobile Platform Specifics:** Mobile browsers, particularly iOS Safari, enforce specific media playback policies (requiring `playsInline`, `muted`, and `autoPlay` on the video stream). Client hardware possesses sufficient processing capability to execute client-side image compression (`browser-image-compression`) and interactive canvas manipulation without UI degradation.
  - **Projector & Live Wall Environment:** Venue projector screens and smart TVs displaying the Live Photo Wall run browsers that support the Fullscreen API and Screen Wake Lock API to prevent display sleep or screen savers during live event operations.

- **Event Scale & Concurrency Profile:**
  - **Venue Network Connectivity:** Event venues provide adequate 4G/5G cellular coverage or Wi-Fi connectivity for attendees to upload composite photo strips (target payload size ~1–2 MB after client-side compression).
  - **Concurrency Target:** The application is architected and sized to support events with up to **50 concurrent active guests** simultaneously capturing, decorating, and uploading photo strips without degrading FastAPI ASGI request queues or saturating real-time WebSocket rooms.
  - **Real-Time Synchronization:** The Live Photo Wall maintains a persistent WebSocket connection (`python-socketio` / `socket.io-client`) scoped to the specific event room, with built-in client-side reconnection handling and `photo.id` deduplication to withstand intermittent venue network drops.

- **Cloud Media Storage & Server Architecture (Zero Local Disk Policy):**
  - **Cloud Media Offloading:** Neither the PostgreSQL database nor the application server's local file system stores raw image binaries. All captured photo strips and host/admin asset graphics (frames, stickers) are stored in Cloudinary.
  - **CORS & Canvas Taint Prevention:** External asset graphics served from Cloudinary are configured with permissive CORS headers (`crossOrigin="anonymous"`) so client-side canvas rasterization (`toBlob()`) can export decorated images without triggering canvas taint security exceptions.
  - **In-Memory Streaming for Bulk Exports:** Host bulk album exports are processed dynamically in server RAM using Python's `zipfile` and `io.BytesIO` buffers alongside asynchronous HTTP client streaming (`httpx`), streaming the compressed ZIP directly to the client without writing temporary archive files to disk.
  - **Zero-Cost Hosting Quotas:** The platform runs entirely on free/educational service tiers (Vercel/Netlify for frontend, Render for FastAPI backend, Neon/Supabase for PostgreSQL, Cloudinary, and Groq API) without exceeding compute limits, database storage, or monthly API quotas during course evaluations.

- **Session & Identity Model:**
  - **Ephemeral Guest Mode:** Event guests do not require account registration or persistent database records; they operate on scoped, short-lived Guest JWT tokens containing only the active `event_id` and temporary display name.
  - **Host & Admin Governance:** Host and administrator access is secured via salted bcrypt password hashing and FastAPI role-based access control (RBAC) middleware.

- **Team Commitment & Cross-Team Collaboration:**
  - Each of the 5 team members commits an average of 10–12 hours per week to development, peer reviews, sprint ceremonies, and documentation.
  - Frontend and backend teams coordinate API contracts using OpenAPI specifications (`openapi-typescript`), utilizing Mock Service Worker (MSW) on the frontend during early sprint weeks to allow parallel implementation before full API integration.

##### Dependencies:

- **Groq Cloud API:** High availability and sub-second response times for the Groq cloud endpoint running Llama 3 models with structured JSON extraction mode (`response_format={"type": "json_object"}`).
- **Cloudinary Storage Services:** Continuous uptime and API availability of Cloudinary for multipart media uploads, image hosting, and CDN delivery.
- **Spec Kit Tooling:** Functional operation of the Spec Kit command-line generator and specification templates within the project repository.
- **Cloud Infrastructure Providers:** Uptime and stability of Vercel/Netlify (frontend hosting), Render (FastAPI backend service), and Neon/Supabase (managed PostgreSQL database).
- **Atlassian Jira & GitHub Services:** Operational availability of Jira Cloud for Scrum backlog and sprint governance, and GitHub for source version control, pull request peer reviews, and automated CI validations.

---

### 3. Project Organization

#### 3.1. Team Structure and Member Roles

The SnapBooth engineering team consists of 5 members. While every member participates across all phases of the Software Development Life Cycle (SDLC) under Scrum principles, distinct leadership and technical domains are assigned to ensure absolute accountability and code ownership:

```mermaid
flowchart TD
    subgraph Management ["Project Leadership"]
        PM["Phạm Nguyễn Thanh Tùng<br/><b>Project Manager / Scrum Master</b><br/><i>Full-Stack Coordination</i>"]
    end

    subgraph FrontendTeam ["Frontend Engineering"]
        FE_Lead["Trần Quang Minh<br/><b>Frontend Lead</b><br/><i>UI/UX, Canvas Editor, Dashboards</i>"]
        FS_Dev["Nguyễn Minh Hoàng<br/><b>Full-Stack Developer</b><br/><i>Asset Management, UI Integration</i>"]
    end

    subgraph BackendTeam ["Backend & AI Engineering"]
        BE_Lead["Phan Ngọc Duy<br/><b>Backend Lead & AI Specialist</b><br/><i>API Arch, Database, Groq AI Integration</i>"]
        BE_Dev["Phạm Lâm Quyền<br/><b>Backend Developer</b><br/><i>Auth, Session Logic, Photo Storage</i>"]
    end

    PM <--> FE_Lead
    PM <--> BE_Lead
    FE_Lead --> FS_Dev
    FS_Dev --> FE_Lead
    BE_Lead <--> BE_Dev
    FS_Dev <--> BE_Dev
```

##### Member Responsibilities:

| Team Member | Student ID | Primary Roles | Key Responsibilities & Module Ownership |
|---|---|---|---|
| **Phạm Nguyễn Thanh Tùng** | 24127260 | Project Manager / Scrum Master + Full-Stack Developer | Project schedule management, Jira backlog administration, sprint planning, cross-functional milestone tracking, release coordination, repository governance. Contributes full-stack implementation to initial project scaffolding, core shell layouts, responsive container design, and system integration. |
| **Trần Quang Minh** | 24127452 | Frontend Lead + Full-Stack Developer | Frontend architecture design, UI component library standards, state management implementation, interactive Photo Canvas Editor (Fabric.js), host/admin management dashboards, responsive design optimization, and frontend code reviews. |
| **Phạm Lâm Quyền** | 24127116 | Backend Developer | RESTful API service implementation, PostgreSQL relational schema design, database migrations, authentication & authorization middleware (JWT/OAuth), session lifecycle controllers, and cloud media asset persistence. |
| **Phan Ngọc Duy** | 24127354 | Backend Lead + AI Specialist | Backend architecture oversight, API contract specifications, security enforcement, album aggregation/moderation services, and end-to-end design and integration of the AI Concept Advisor pipeline via Groq API. |
| **Nguyễn Minh Hoàng** | 24127172 | Full-Stack Developer | Cross-tier feature integration, sticker and asset library management services, live album gallery components (masonry grid and slideshow view), client-server communication hooks, integration testing, and deployment verification. |

---

#### 3.2. Risk Management Plan

To prevent schedule disruptions, technical failures, and quality degradation, the team has conducted a risk assessment identifying 5 primary risk factors, along with actionable mitigation strategies for each:

| Risk ID | Category | Description | Mitigation Strategy |
|---|---|---|---|
| **RSK-01** | Technical / Hardware | **Camera & Canvas Browser Incompatibilities:** Differing mobile browser implementations (iOS WebKit vs. Android Chromium) may cause camera permission failures, black screens, or canvas rendering scale distortions. | Enforce HTML5 WebRTC standard constraints; build a dedicated device-agnostic camera abstraction module with fallbacks; conduct cross-device testing on actual iOS/Android hardware starting early in Sprint 2. |
| **RSK-02** | External Service | **Groq API Rate Limits, Latency, or Outages:** The AI Concept Advisor depends on the Groq cloud endpoint. High response latency or API downtime during live evaluation would disrupt user flow. | Architecture uses single-shot intent extraction (1 LLM call) returning strict JSON tags; aggressive in-memory and database caching for popular keywords; client-side timeout thresholds set to 2.5 seconds; fall back to an internal deterministic rule-based keyword matcher if Groq fails or times out. |
| **RSK-03** | Team / Resource | **Member Unavailability or Workload Imbalance:** Academic midterms, unforeseen illnesses, or personal emergencies could result in missed sprint commitments. | Maintain transparent Jira task breakdowns with sub-tasks capped at <= 8 hours; maintain pair-development partnerships (Tung/Hoang for full-stack, Duy/Quyen for backend, Minh/Hoang for frontend); conduct bi-weekly standups; Project Manager promptly redistributes workload if blockers arise. |
| **RSK-04** | Project Scope | **Scope Creep in Canvas Editor & Decoration Tools:** Attempting to build an overly complex graphics suite (vector manipulation, advanced layer blending, animations) may overwhelm development capacity. | Strictly freeze core MVP editor requirements to essential operations: frame overlay, sticker placement, text captioning, rotation, scaling, and basic color presets. Document advanced tools as post-v1 enhancements. |
| **RSK-05** | Integration / Quality | **Spec Drift and API Contract Mismatches:** Frontend and backend developers working in parallel may introduce divergent payload schemas, causing late integration breakdowns. | Adopt Spec Kit workflow to establish specification-first contracts; define formal OpenAPI / JSON schemas before implementing endpoints; enforce mandatory PR reviews involving both a frontend and a backend engineer. |

---

### 4. Project Plan

The SnapBooth engineering lifecycle is organized strictly under the **Scrum Agile Methodology**. Disregarding traditional RUP phases, the project is structured into **5 sequential Sprints**, each lasting 2–3 weeks and directly corresponding to a course Project Assignment (PA1 through PA5).

---

#### 4.1. Detailed Tasks for Upcoming Sprint: Sprint 2 (PA2)

**Sprint 2 Duration:** October 27, 2026 – November 10, 2026\
**Sprint Goal:** Finalize the formal Project Plan and Vision Document, complete Spec Kit initialization inside the repository, conduct team-wide Spec Kit training, configure Jira boards, and execute initial frontend/backend architecture spikes.

In accordance with course guidelines, all project activities—including report writing, tooling configuration, coding spikes, and self-training—are logged as valid tasks. Each task is performed by one designated member and reviewed by another member:

| Task Key | Task Summary | Type | Performed By | Reviewed By | Start Date | Due Date | Estimated Effort | Description & Deliverable |
|---|---|:---:|---|---|:---:|:---:|:---:|---|
| **SB-11** | Draft Section A: Project Plan | Documentation | Phạm Nguyễn Thanh Tùng | Trần Quang Minh | 2026-10-27 | 2026-11-02 | 10h | Author full project plan covering project overview, team RACI, risk management, Scrum schedule, build plan, and task breakdowns in Markdown. |
| **SB-12** | Review & Refine Section A Plan | Documentation / Review | Trần Quang Minh | Phạm Nguyễn Thanh Tùng | 2026-11-02 | 2026-11-04 | 4h | Cross-review Project Plan for consistency with Jira sprint board, verify risk contingencies, and refine formatting. |
| **SB-13** | Draft Section B: Vision Document Core | Documentation | Phan Ngọc Duy | Phạm Lâm Quyền | 2026-10-28 | 2026-11-03 | 10h | Formulate formal Problem Statement and Product Positioning tables, define stakeholder summaries, user personas, and target environments. |
| **SB-14** | Detail Vision Features & User Workflows | Documentation | Nguyễn Minh Hoàng | Phan Ngọc Duy | 2026-10-30 | 2026-11-05 | 8h | Expand 10 functional groups with 3–5 sentence rationales, and design representative Mermaid workflow diagrams for guest capture and host moderation. |
| **SB-15** | Define Non-Functional Requirements | Documentation | Phạm Lâm Quyền | Trần Quang Minh | 2026-11-01 | 2026-11-06 | 6h | Specify quantifiable performance, security, availability, and usability criteria (e.g., page load < 2s, camera init < 1.5s, 100 concurrent guests). |
| **SB-16** | Consolidate & Review Section B Vision | Documentation / Review | Trần Quang Minh | Nguyễn Minh Hoàng | 2026-11-05 | 2026-11-07 | 4h | Conduct end-to-end review of Vision Document to ensure alignment with PA1 proposal and system scope. |
| **SB-17** | Initialize Spec Kit & Generate Constitution | Tooling / Dev | Phạm Lâm Quyền | Phan Ngọc Duy | 2026-10-27 | 2026-10-31 | 6h | Execute Spec Kit setup commands in the repository, configure templates, and generate the foundational `constitution.md` file. |
| **SB-18** | Complete Spec Kit Self-Training (Team) | Self-Training | All Members (Lead: Tùng) | Phạm Nguyễn Thanh Tùng | 2026-10-28 | 2026-11-04 | 15h (3h/ea) | Every member completes official Spec Kit video tutorials, records screenshot evidence, and writes individual training summaries. |
| **SB-19** | Compile Section C Spec Kit Report | Documentation | Phạm Lâm Quyền | Phạm Nguyễn Thanh Tùng | 2026-11-04 | 2026-11-07 | 5h | Assemble training completion logs, screenshots, and initialization outputs into Section C Markdown. |
| **SB-20** | Technical Spike: WebRTC Camera Permissions | Coding Spike | Trần Quang Minh | Nguyễn Minh Hoàng | 2026-11-02 | 2026-11-07 | 8h | Prototype HTML5 `getUserMedia` camera constraints, aspect ratio handling, and mirror toggle across desktop and mobile browsers. |
| **SB-21** | Technical Spike: Groq API Single-Shot Extraction | Coding Spike | Phan Ngọc Duy | Phạm Lâm Quyền | 2026-11-03 | 2026-11-08 | 8h | Test lightweight prompt-to-JSON extraction of aesthetic tags using Groq API SDK, benchmarking latency and token consumption. |
| **SB-22** | Configure Jira Sprint 2 Board & Metrics | Project Mgmt | Phạm Nguyễn Thanh Tùng | Trần Quang Minh | 2026-10-27 | 2026-10-29 | 3h | Set up Sprint 2 board on Atlassian Jira, create issues SB-11 through SB-26, assign estimations and strict due dates. |
| **SB-23** | Conduct Sprint Planning & Daily Standups | Process / Mgmt | Phạm Nguyễn Thanh Tùng | All Members | 2026-10-27 | 2026-11-08 | 5h | Facilitate Sprint 2 planning meeting and two weekly standup sessions; document minutes, task transitions, and blocker resolutions. |
| **SB-24** | Author Section D: AI Usage & Weekly Report | Documentation | Nguyễn Minh Hoàng | Phạm Lâm Quyền | 2026-11-06 | 2026-11-09 | 6h | Log all AI tool interactions (Copilot, Cursor, Gemini) used during Sprint 2 and transcribe weekly meeting records into Section D. |
| **SB-25** | Sprint 2 Review, Retrospective & Package | Process / Mgmt | Phạm Nguyễn Thanh Tùng | All Members | 2026-11-09 | 2026-11-10 | 4h | Hold Sprint 2 retrospective meeting, convert Markdown reports to PDF, export Git commit logs, and compile `PA2-Group03.zip`. |

---

#### 4.2. Planned Tasks for Later Sprints

For subsequent sprints, the team has outlined the planned tasks and work packages to be assigned at the start of each corresponding sprint:

##### Sprint 3 (PA3): Specifications, Prototyping & First Functional Group Implementation
*Estimated Timeline: November 11, 2026 – November 25, 2026*
- **SB-301 (Doc):** Review TA feedback on PA2 Project Plan and Vision Document; author comprehensive `Changes.md` log.
- **SB-302 (Doc):** Update and refine Project Plan and Vision Document to 2nd submission status.
- **SB-303 (Design):** Construct comprehensive system Use-Case Model in Mermaid covering all 10 functional groups and user roles.
- **SB-304 (Design):** Draft formal Use-Case Specifications for Core Flows (Guest Join, Camera Capture, Canvas Editor, Album Sharing, Admin Moderation).
- **SB-305 (UI/UX):** Design interactive UI prototypes (Figma / v0) for all specified use-case flows and embed prototype screens into specifications.
- **SB-306 (Spec Kit):** Create Spec Kit specifications, execution plans, and task breakdowns for Functional Group 4 (Camera Capture & Session Join).
- **SB-307 (Frontend):** Implement live camera viewport component, countdown timer overlay, mirror mode, and burst capture buffer.
- **SB-308 (Backend):** Implement Session Join API, ephemeral guest authentication, and temporary photo capture upload endpoint.
- **SB-309 (Integration):** Full-stack integration of end-to-end capture flow from QR scan to multi-shot capture completion.
- **SB-310 (Media):** Record, narrate, and publish video demonstration showcasing working FG4 functionality on YouTube.
- **SB-311 (Process):** Manage Sprint 3 Jira board, facilitate Scrum ceremonies, maintain AI usage log, and compile weekly meeting records.

##### Sprint 4 (PA4): Architecture, Deployment Design & Expanded Implementation
*Estimated Timeline: November 26, 2026 – December 10, 2026*
- **SB-401 (Doc):** Address TA feedback on PA3 Use-Case Specifications; document updates in cumulative `Changes.md`.
- **SB-402 (Architecture):** Formulate System Tech Stack definition and construct C4 Level 1 System Context Diagram with written narrative.
- **SB-403 (Architecture):** Develop C4 Level 2 Container Diagram delineating Web Client, Backend API, PostgreSQL DB, and Cloud Storage.
- **SB-404 (Architecture):** Develop C4 Level 3 Component Diagrams for Frontend Container (Editor Engine) and Backend Container (Session & Asset Services).
- **SB-405 (DevOps):** Design Deployment Diagram mapping containers to cloud infrastructure (Vercel, Render, Supabase, Groq).
- **SB-406 (Spec Kit):** Execute Spec Kit workflows for Functional Group 6 (Photo Editor Canvas) and Functional Group 8 (Event Album & Live Wall).
- **SB-407 (Frontend):** Build Fabric.js interactive canvas editor: sticker drag/resize/rotate, frame overlay, typography, and color grading filters.
- **SB-408 (Frontend):** Implement Live Photo Wall masonry gallery, slideshow mode with auto-scroll, and photo detail modal.
- **SB-409 (Backend):** Build Asset Library metadata querying service and Host Moderation APIs (photo approval, deletion, download aggregation).
- **SB-410 (Integration):** Integrate canvas export with album submission pipeline; include auto-generated Spec Kit test cases.
- **SB-411 (Media):** Record, narrate, and submit video demonstration for newly implemented functional groups FG6 and FG8.
- **SB-412 (Process):** Track Sprint 4 Jira metrics, execute Scrum meetings, log AI tool interactions, and compile submission package.

##### Sprint 5 (PA5): Quality Assurance, AI Finalization, System Hardening & Live Demo
*Estimated Timeline: December 11, 2026 – December 25, 2026*
- **SB-501 (QA):** Formulate comprehensive System Test Plan detailing test objectives, scope, environment, and entry/exit criteria.
- **SB-502 (QA):** Design at least 50 functional test cases across 5 selected use cases, including edge cases and AI Concept Advisor validation.
- **SB-503 (QA):** Review and refine all test cases previously generated by Spec Kit across Sprints 3 and 4.
- **SB-504 (QA):** Execute manual and automated test suites; record pass/fail results, logs, and screenshots.
- **SB-505 (QA):** Log all discovered defects into formal Bug Reports linked to corresponding test cases; verify bug fixes.
- **SB-506 (Dev/AI):** Finalize AI Concept Advisor: connect frontend natural language prompt bar to Groq backend extraction and scoring engine.
- **SB-507 (Dev):** Complete remaining functional groups: FG7 (Custom Asset Uploads), FG9 (Social Sharing & ZIP Export), FG10 (Admin Oversight).
- **SB-508 (Doc):** Author final Reflective Report (team retrospective, Spec Kit evaluation, AI tool reflections, and constructive SDLC feedback).
- **SB-509 (Audit):** Review and update all previous project documents (PA1 through PA5) to ensure full consistency with final codebase.
- **SB-510 (Demo):** Conduct dry-run rehearsals for the 15-minute live oral software demonstration involving all 5 team members.
- **SB-511 (Delivery):** Final release packaging, repository git log verification, and submission of `PA5-Group03.zip`.

---

#### 4.3. Build and Release Plan

To guarantee progressive integration and prevent last-minute deployment catastrophes, the team will produce **5 formal software builds** across the 5 sprints, culminating in the production release demonstrated at the end of the semester:

| Build Version | Release Milestone | Target Date | Target Features & Functional Scope | Testing & Quality Gate Focus |
|---|---|:---:|---|---|
| **Build v0.1** | Repository Scaffold | Sprint 1 (2026-10-25) | Monorepo structure, development environment setup, base `.gitignore`, and documentation hierarchy. | Toolchain verification, linter/formatter execution, clean repository clone check. |
| **Build v0.2** | Spec Kit Workspace Alpha | Sprint 2 (2026-11-09) | Spec Kit integration, project constitution, initial camera capture spike, Groq API extraction testbed. | Spec Kit template verification, cross-browser WebRTC camera access validation. |
| **Build v0.3** | Functional Core Alpha | Sprint 3 (2026-11-23) | **FG4 (Camera Capture)** & **FG3 (Guest Join):** QR-based session onboarding, live preview, countdown, burst capture, retake flow. | Device compatibility testing (iOS/Android browsers), camera stream stability, API contract validation. |
| **Build v0.4** | Creative Suite Beta | Sprint 4 (2026-12-08) | **FG6 (Photo Editor)** & **FG8 (Event Album):** Interactive canvas decoration, sticker/frame layers, live photo wall, host moderation. | Multi-touch gesture responsiveness, canvas rendering fidelity, WebSocket live album sync, load testing on album grid. |
| **Build v1.0** | Final Production Release | Sprint 5 (2026-12-22) | **All 10 Functional Groups + AI Concept Advisor:** Full end-to-end workflow, prompt-driven recommendations, ZIP downloads, admin suite. | Execution of 50+ formal test cases, regression testing, bug remediation verification, live demo rehearsal validation. |

---

#### 4.4. Schedule and Jira Consistency

The project schedule is synchronized directly with our team's Atlassian Jira workspace ([phamlamquyen1707.atlassian.net](https://phamlamquyen1707.atlassian.net)). All tasks defined in Section 4.1 are tracked as individual Jira issues under the **SnapBooth (SB)** board.

- **Sprint Cadence:** Fixed 2–3 week timeboxes with strict start and closure dates.
- **Estimation Standard:** Story points estimated using Fibonacci scale (1, 2, 3, 5, 8) based on complexity and risk. Sub-tasks are strictly estimated in hours (maximum 8h per sub-task to guarantee visibility).
- **Workflow States:** Tasks transition across `To Do` $\rightarrow$ `In Progress` $\rightarrow$ `In Review` $\rightarrow$ `Done`.
- **Definition of Done (DoD):** A task is marked `Done` only when:
  1. The code or document matches the acceptance criteria defined in Jira.
  2. Peer review is formally completed and signed off by the assigned reviewer.
  3. All related unit/functional checks pass without regressions.
  4. Work is merged into the integration branch and documented in the corresponding report.

---

## B - Vision Document

**Performed by:** Phạm Lâm Quyền, Phan Ngọc Duy, Nguyễn Minh Hoàng | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền, Phan Ngọc Duy, Nguyễn Minh Hoàng

### 1. Introduction

**Performed by:** Phạm Lâm Quyền | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền

#### 1.1. Purpose

SnapBooth is a web-based event photobooth platform designed for events such as weddings, birthday parties, and corporate events. The system allows event hosts to create photobooth sessions and invite guests to participate by scanning a QR code. Guests can capture and customize photos using their own devices, while all photos are collected in a shared event album.

This document aims to establish a common understanding of the problems SnapBooth intends to solve, its target users, and the value it provides. It also identifies the needs and expectations of stakeholders to guide the development team throughout the project.

#### 1.2. References

The following documents and resources are used as references for this Vision Document:

- PA1 – SnapBooth Project Proposal.
- PA1 – Existing Application Survey and Comparison.
- SnapBooth Project Requirements and Team Discussions.
- Technical design and proposed backend architecture of SnapBooth.

---

### 2. Positioning

**Performed by:** Phạm Lâm Quyền | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền

#### 2.1. Problem Statement

| Element | Description |
|---|---|
| **The problem of** | Event organizers and guests having to use separate tools or manual methods to capture, customize, collect, and share event photos. |
| **Affects** | Event hosts, event organizers, and guests participating in weddings, birthday parties, corporate events, and other social events. |
| **The impact of which is** | The photo-taking experience may become less interactive, photo collection may be inconvenient, and event memories may be scattered across different devices or platforms. |
| **A successful solution would be** | A web-based photobooth platform that combines photo capture, customization, QR-code guest access, and a shared event album in one system. |

#### 2.2. Product Position Statement

| Element | Description |
|---|---|
| **For** | Event organizers, event hosts, and guests who want a convenient and interactive way to capture and share event memories. |
| **Who** | Need a simple platform to create photobooth sessions, take customized photos, and collect photos from multiple participants. |
| **The product name** | SnapBooth |
| **That** | Is a web-based event photobooth platform that allows hosts to manage events and guests to capture, decorate, and share photos through a QR-code-based access process. |
| **Unlike** | Traditional photobooth services or separate photo-sharing platforms that focus on only certain parts of the event photo experience. |
| **Our product** | Combines interactive photo capture, frame and sticker customization, QR-code guest access, and a shared event album. It also provides an AI Concept Advisor to help users discover suitable visual assets based on their event themes. |

---

### 3. Stakeholder and User Descriptions

**Performed by:** Phạm Lâm Quyền | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền

#### 3.1. Stakeholder Summary

The main stakeholder groups are:

| Stakeholder | Description | Main Interest |
|---|---|---|
| **Users (Host and Guest)** | People who directly interact with the SnapBooth system. Hosts create and manage events, while guests join events and take photos. | Convenient event management, easy photo capture, customization, and photo sharing. |
| **Customers** | Individuals or organizations that purchase or use SnapBooth as a service, such as wedding couples, event organizers, companies, and event agencies. A customer may appoint a Host to manage an event. | A convenient photobooth solution that improves the event experience and helps preserve event memories. |
| **Development Team** | The team responsible for analyzing, designing, developing, testing, and maintaining SnapBooth. | Clear requirements, manageable development tasks, technical feasibility, and successful project delivery. |
| **External Service Providers** | Third-party services that support the system, such as Cloudinary for image storage, Groq for AI-related processing, and hosting or deployment providers. | Reliable integration, proper service usage, and stable system operation. |

#### 3.2. User Summary

SnapBooth has two main types of direct users: Host and Guest.

| User Type | Description | Responsibilities |
|---|---|---|
| **Host** | The event organizer or person responsible for managing a photobooth event. | Creates and configures events, generates QR codes, monitors event photos, manages the album, and downloads collected photos. |
| **Guest** | A participant who joins an event through a QR code or event link. Guests do not need to create a permanent account. | Joins an event, accesses the camera, captures photos, selects layouts or decorations, and submits photos to the shared album. |

#### 3.3. User Environment

The SnapBooth system is designed to operate in a web-based environment and support users through different devices.

- **Host Environment:**
  - Hosts access the system through a web browser on a laptop, desktop, tablet, or smartphone.
  - Hosts need an internet connection to create and manage events.
  - Hosts use the system to generate QR codes, monitor uploaded photos, manage event albums, and download photos.

- **Guest Environment:**
  - Guests mainly access SnapBooth using smartphones through a web browser.
  - Guests scan the event QR code or open the event link to join a photobooth session.
  - Their devices need camera access and an internet connection to capture and upload photos.
  - Guests can use available photo layouts, frames, and stickers to customize their photos.

- **Development Team Environment:**
  - The development team uses computers and modern development tools (VS Code, Git, Docker, Node.js, Python) to build, test, and maintain the application.
  - The team works with the frontend, backend, database, and third-party service integrations.
  - Development and testing require a stable internet connection and suitable software development environments.

- **External Service Environment:**
  - Cloudinary is used for storing, optimizing, and serving uploaded photos and asset graphics.
  - Groq API is used for single-shot natural language processing to support the AI Concept Advisor.
  - Cloud hosting and deployment services (Vercel, Render, Neon/Supabase) make the web application accessible over secure HTTPS.

#### 3.4. Summary of Key Stakeholder or User Needs

| Stakeholder / User | Key Needs |
|---|---|
| **Host** | Easily create and configure events, generate QR codes, monitor guest uploads, manage the event album, and download collected photos. |
| **Guest** | Join an event without creating an account, access the camera easily, capture multiple photos, customize photos with layouts and decorations, and upload them conveniently. |
| **Customers** | Have an easy-to-use photobooth solution that makes events more interactive and allows participants to preserve and share memories. |
| **Development Team** | Have clear requirements, a manageable system architecture, suitable development tools, and reliable integration with external services. |
| **External Service Providers** | Receive valid API requests, follow service usage requirements, and maintain stable communication with the SnapBooth application. |

#### 3.5. Alternatives and Competition

Before developing SnapBooth, the team surveyed existing web-based photobooth and event photo-sharing applications. Two reference applications identified in PA1 are PhotoXinhh and Kululu.

##### PhotoXinhh
PhotoXinhh is a browser-based photobooth application that focuses on photo capture and customization. Based on the PA1 survey, users can select layouts, use countdown timers for multi-shot capture, and customize photos using frames and stickers through a canvas editor.

Its main strength is providing an interactive photo-taking experience with customization features. However, shared event management and centralized photo collection are not identified as its main focus in the PA1 comparison.

##### Kululu
Kululu is a platform designed for collecting and sharing event photos. It allows guests to join an event through a QR code and upload photos to a shared gallery. It also supports a Live Photo Wall, allowing event photos to be displayed during the event.

Its main strength is simplifying photo collection from multiple guests. Compared with PhotoXinhh, its main focus is event photo sharing rather than interactive multi-shot capture and in-browser photo decoration, as described in the PA1 survey.

##### Comparison of Existing Applications

| Criteria | PhotoXinhh | Kululu | SnapBooth |
|---|:---:|:---:|:---:|
| Web-based access | Yes | Yes | Yes |
| QR-code event joining | Not identified as a key feature in PA1 | Yes | Yes |
| Multi-shot capture with countdown | Yes | Not identified as a main focus in PA1 | Planned |
| Frames and stickers | Yes | Not identified as a main focus in PA1 | Planned |
| Shared event photo album | Not identified as a key feature in PA1 | Yes | Planned |
| Live Photo Wall | Not identified as a key feature in PA1 | Yes | Planned |
| AI-based asset recommendation | Not identified in PA1 | Not identified in PA1 | Planned |

##### Competitive Analysis and Opportunities
Based on the PA1 survey, PhotoXinhh and Kululu focus on different parts of the event photo experience. PhotoXinhh provides interactive photo capture and customization features, while Kululu focuses on QR-code-based photo collection and shared event galleries.

SnapBooth aims to combine these capabilities into one platform. Guests can join an event through a QR code, capture multiple photos, customize them with layouts, frames, and stickers, and upload them to a shared event album. Hosts can manage the event and access the collected photos in one place.

In addition, SnapBooth plans to introduce an AI Concept Advisor. This feature will analyze the user's event description and recommend suitable frames and stickers from the project's available asset database. This is intended to make asset selection easier and provide a more personalized photobooth experience. Therefore, SnapBooth's main opportunity is to provide an integrated event photobooth experience that combines interactive photo-taking, customization, and centralized event photo collection.

---

### 4. Product Overview

**Performed by:** Phạm Lâm Quyền, Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền

#### 4.1. Product Perspective

SnapBooth is an independent, web-based software application designed to provide an integrated photobooth and collaborative album experience for modern events. It bridges the gap between physical photobooth kiosks (which require expensive dedicated hardware, on-site personnel, and physical queues) and traditional digital photo-sharing platforms (which lack interactive multi-shot capture, frame/sticker customization, and real-time event wall presentation). 

SnapBooth operates as a distributed web application consisting of a responsive frontend client interacting with a centralized backend API, a relational database, cloud media storage, and an external LLM inference endpoint:
- **Client Tier:** Responsive web interface accessible across desktop, tablet, and mobile browsers, performing local camera stream rendering and client-side canvas manipulations.
- **Backend Tier:** RESTful API services and real-time WebSocket communication handling event configuration, guest session issuance, asset querying, and live photo synchronization.
- **Data & Storage Tier:** Relational database for structured entity and metadata persistence, combined with external cloud storage (Cloudinary) for media file hosting.
- **AI Service:** Single-shot LLM intent extraction endpoint (Groq API) providing prompt analysis to drive theme recommendations.

#### 4.2. Assumptions and Dependencies

- **Assumptions:**
  - Users access SnapBooth via modern desktop or mobile web browsers with camera support (Chromium >= 110, iOS Safari >= 16, Firefox >= 115).
  - Mobile camera capture requires secure HTTPS communication with valid SSL certificates.
  - Event venues provide adequate Wi-Fi or cellular network coverage for photo uploads.
  - Guest interactions are ephemeral and operate on temporary session tokens without requiring mandatory account registration.
  - All captured images and asset graphics are stored in cloud storage (Cloudinary) without relying on persistent local server disk storage.
  - Sizing assumes up to 50 concurrent active guests per event session.
- **Dependencies:**
  - Operational uptime and rate limits of the Groq API for single-shot AI intent extraction.
  - Cloudinary service availability and CORS configuration for asset and photo delivery.
  - Cloud hosting platforms (Vercel/Netlify for frontend, Render for backend, Neon/Supabase for PostgreSQL).
  - Atlassian Jira and GitHub for team collaboration, version control, and sprint tracking.

---

### 5. Product Features

**Performed by:** Phan Ngọc Duy | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phan Ngọc Duy

#### 5.1. Authentication & Account (Role-Based Access)
This feature provides a secure access gateway for Hosts and Admins supporting registration, log-in, password reset, and profile updates using salted password hashing and stateless token-based authentication, alongside a frictionless "Guest Mode". It is essential to strictly isolate administrative routes via role-based access control and protect sensitive event settings without erecting tedious sign-up walls for casual event attendees. Consequently, Hosts and Admins benefit from robust account security and personalized management, while Guests enjoy instant, barrier-free access to the photobooth experience.

#### 5.2. Photobooth Session & Event Management
Serving as the control center for organizers, this module allows Hosts to create, configure, and close event sessions by setting countdown timers, default layouts, and privacy modes (*Public*, *Private*, or *Moderated*). Furthermore, the system dynamically generates a unique, downloadable QR code and short alphanumeric passcode linking directly to the active session. This functionality is needed to give Hosts full control over their event's lifecycle and ensure the digital photobooth matches the gathering's theme and schedule. Event Hosts are the primary beneficiaries, gaining a centralized dashboard to effortlessly initialize, monitor, and conclude their digital events.

#### 5.3. Guest Join & Access (Frictionless Onboarding)
Guests can join a live event session within seconds simply by scanning the Host's dynamic QR code or entering a short event code on any web browser, with the option to set a temporary display name or participate anonymously. Upon entry, the system issues a scoped, limited-lifespan session token that authorizes guest operations strictly within that specific event. This feature is crucial for eliminating onboarding friction—such as mandatory app installations or account registrations—thereby maximizing guest participation during fast-paced gatherings. Guests benefit from an immediate "scan-and-go" photobooth experience, while Hosts benefit from higher guest engagement and spontaneous photo contributions.

#### 5.4. Camera Capture
Operating directly within the browser using standard web media capture interfaces, this feature provides a live camera feed with mirror-mode toggles, customizable countdown timers (3s, 5s, 10s), and automated multi-shot burst sequencing. It also includes an individual frame retake mechanism, allowing users to discard and recapture unsatisfactory shots before moving forward. This capability is needed to faithfully replicate the nostalgic physical photobooth experience on any smartphone, tablet, or desktop with zero latency. Guests benefit from complete control over their poses, timing, and shot composition, ensuring they only preserve their best moments.

#### 5.5. Layout & Frame Selection
Users can structure their captures into classic photobooth arrangements—including single portraits, 2x2 square grids, or 1x4 vertical strips—and overlay thematic frames such as Wedding borders, Birthday banners, or seasonal holiday designs. The system dynamically scales and masks the captured frames into the designated slots of the chosen layout template. This feature is necessary to transform plain webcam shots into cohesive, event-themed souvenirs that capture the spirit of the occasion. Guests benefit from versatile formatting options that add aesthetic polish and personalization to their memories.

#### 5.6. Photo Editor
After capturing their shots, users enter an interactive canvas editor where they can apply color filter presets (e.g., Grayscale, Sepia, Vintage), add custom typography, draw freehand doodles, and drag, resize, or rotate decorative stickers. High-resolution graphical rendering and layer transformations are processed directly on the client device to guarantee smooth, real-time visual feedback. This capability is vital for empowering attendees to express their creativity and craft unique digital keepsakes. Guests directly benefit from an intuitive, responsive editing toolkit that elevates raw camera frames into personalized art.

#### 5.7. Sticker & Asset Management
This module provides a centralized media library where Admins and Hosts can upload and manage custom frames, stickers, and overlays stored in cloud media storage. Assets are categorized and tagged with structured metadata (`theme`, `mood`, `color`, and an `"Others"` fallback) to organize design elements and support discovery. Restricting uploads to organizers prevents cloud storage exhaustion while ensuring content quality and appropriateness for the event. Hosts benefit from the flexibility to introduce bespoke branding and tailored graphics, while Guests enjoy access to a curated catalog of thematic decorations.

#### 5.8. Event Album & Gallery
All finalized photo strips are aggregated into a shared digital album featuring a responsive masonry layout designed for both mobile browsing and venue projector screens (Live Photo Wall). Approved photos are synchronized across connected clients in real time, seamlessly appearing on the live wall as soon as they are submitted. Additionally, guests and hosts can browse submissions, apply filters, and favorite photos, while Hosts in *Moderated* mode can review, approve, or hide pending uploads before they appear publicly. This feature unites individual attendee snapshots into a collective, interactive gallery that enlivens the venue atmosphere while safeguarding content standards.

#### 5.9. Sharing & Download
Once photos are finalized, users can download their decorated strips in high-resolution raster formats (JPG/PNG) or generate shareable public links optimized for social media platforms such as Facebook and Zalo. For Event Hosts, the system provides a one-click bulk export feature that packages all approved event images into a compressed ZIP archive for instant download. This functionality is essential for preserving high-fidelity digital memories and facilitating effortless social distribution post-event. Guests benefit from immediate personal copies for social sharing, while Hosts receive a comprehensive, single-click archive of their entire celebration.

#### 5.10. Admin & Moderation
The Admin Dashboard delivers platform-wide governance, equipping system administrators with tools to manage host accounts (suspend/activate), review flagged submissions, remove violating media, and track platform-wide health metrics. Every administrative action is verified against role-based authorization policies and recorded in persistent audit logs. This functionality is indispensable for enforcing community standards, preventing malicious abuse, and maintaining legal compliance across all hosted sessions. Platform Administrators and Hosts benefit from a secure, well-governed ecosystem that protects participants from inappropriate content.

#### 5.11. AI Concept Advisor (Flagship AI Feature)
The AI Concept Advisor provides an intent-driven recommendation pipeline designed to eliminate "design paralysis" by suggesting harmonious combinations of frames, filters, and stickers from natural language prompts (e.g., *"Vintage outdoor wedding"*). Rather than relying on costly multi-turn conversations, the feature executes a single-shot intent extraction that maps descriptive phrases into structured aesthetic tags, which a backend scoring algorithm matches against asset metadata. Furthermore, the extracted tags are presented on the user interface as interactive chips, enabling users to swap or refine assets with a single click without initiating additional AI queries. This feature is needed to deliver instant, context-aware styling assistance while keeping compute overhead near zero, directly benefiting Guests with effortless, professional-quality photo compositions.

#### 5.12. Core Application Workflow Diagrams

The following diagrams illustrate the end-to-end user workflows and component interactions across the SnapBooth platform, modeled in Mermaid format in accordance with course requirements.

##### Diagram 1: End-to-End Event Lifecycle & User Workflow

```mermaid
flowchart TD
    classDef optional fill:#eaf6ea,stroke:#5a9a5a
    classDef wait fill:#fff1dc,stroke:#d9922b
    classDef note fill:#fff8c5,stroke:#d4a72c,stroke-dasharray:4 3

    subgraph S1["1. HOST SETS UP THE EVENT"]
        H1["Log in and open Dashboard"] --> H2["Create event: name, date, timer, default layout, privacy mode"]
        H2 --> H3["System generates QR code, event code, and join link"]
        H3 --> H4["Open Live Photo Wall and wait for photos"]
    end

    subgraph S2["2. GUEST JOINS"]
        G1["Scan QR code or enter event code"] --> G2{"Event active?"}
        G2 -- "No" --> G2E["Show error"]
        G2 -- "Yes" --> G3["Receive a Guest Token limited to this event"]
        G3 --> G4["Enter display name or stay anonymous"]
    end

    subgraph S3["3. GUEST CREATES THE PHOTO"]
        P1{"Use AI Advisor? Optional"}
        P1 -- "Yes" --> A1["Describe the event"]
        A1 --> A2["Backend asks Groq once for tags, then matches and scores Assets"]
        A2 --> A3["Suggestions appear as chips, editable with no new AI call"]
        A3 --> P2
        A2 -. "AI fails: continue manually" .-> P2
        P1 -- "No" --> P2["Choose Layout and Frame"]
        P2 --> P3["Camera preview, countdown, burst capture"]
        P3 --> P4{"Happy with all frames?"}
        P4 -- "No" --> P3R["Retake a frame"]
        P3R --> P4
        P4 -- "Yes" --> P5["Edit photo: filter, text, sticker, drawing"]
        P5 --> P6["Upload final photo"]
    end

    subgraph S4["4. SYSTEM STORES AND MODERATES"]
        M1["Backend saves image on Cloudinary and URL plus metadata in PostgreSQL"] --> M2{"Moderated mode?"}
        M2 -- "No" --> M3["Status: approved"]
        M2 -- "Yes" --> M4["Status: pending, Guest sees a waiting message"]
        M4 --> M5{"Host reviews on Moderation Dashboard"}
        M5 -- "Approve" --> M3
        M5 -- "Reject or Hide" --> M6["Status: rejected, never shown on Live Wall"]
        M3 --> M7["Backend broadcasts the new photo to the event room"]
    end

    subgraph S5["5. RESULT"]
        R1["Live Photo Wall shows the photo with confetti"]
        R2["Guest: browse Gallery, favorite, download JPG or PNG, share link"]
        R3["Host: manage Album, export ZIP, share link or QR, close event"]
    end

    N1["Visibility Rule: Approved photos are public; pending photos are private to uploader"]:::note
    M2 -.- N1

    H4 -- "QR code shown at the venue" --> G1
    G4 --> P1
    P6 --> M1
    M7 --> R1
    M7 --> R2
    M7 --> R3

    class A1,A2,A3 optional
    class M4 wait
```

##### Diagram 2: Guest Photo Creation & Real-Time Sync Sequence

```mermaid
sequenceDiagram
    participant HD as Host Dashboard
    participant LW as Live Photo Wall
    participant GA as Guest Web App
    participant BE as Backend (FastAPI)
    participant AI as Groq AI (Llama 3)
    participant DB as PostgreSQL
    participant CL as Cloudinary

    rect rgb(230, 244, 255)
    Note over HD,CL: PHASE 1 - Set up and join
    HD->>BE: Create event
    BE->>DB: Save event
    BE-->>HD: QR code, event code, join link
    LW->>BE: Load approved photos, then join the event room
    GA->>BE: Join with event code
    BE->>DB: Check the event is open
    alt Event is open
        BE-->>GA: Guest Token and event settings
    else Invalid or closed
        BE-->>GA: Error message
    end
    end

    rect rgb(240, 255, 240)
    Note over GA,AI: PHASE 2 - AI Concept Advisor (optional)
    opt Guest uses the AI Advisor
        GA->>BE: Send the event description
        BE->>AI: Extract tags (single call)
        AI-->>BE: JSON tags: theme, mood, color
        BE->>DB: Match and score Assets
        BE-->>GA: Suggested frames, filters, stickers
    end
    Note over GA: Chips can be changed with no new AI call
    end

    rect rgb(255, 248, 230)
    Note over GA: PHASE 3 - Capture and edit (browser only, zero server lag)
    GA->>GA: Camera preview, countdown, burst capture, retake
    GA->>GA: Edit with Fabric.js, export final photo as a Blob
    end

    rect rgb(255, 238, 238)
    Note over GA,CL: PHASE 4 - Upload and storage
    GA->>BE: POST /api/photos (multipart/form-data)
    BE->>CL: Upload the image file
    CL-->>BE: Image URL
    BE->>DB: Save URL, metadata, and status
    BE-->>GA: Upload result
    end

    rect rgb(245, 235, 255)
    Note over HD,LW: PHASE 5 - Moderation and real-time Live Wall
    alt Event is not Moderated
        BE->>LW: new_photo_added to the event room (Socket.io)
        LW->>LW: Show photo with confetti
    else Event is Moderated
        Note over BE,LW: Photo is pending, nothing is emitted
        HD->>BE: Load pending photos, then Approve or Reject
        BE->>DB: Update photo status
        alt Approved
            BE->>LW: new_photo_added to the event room (Socket.io)
        else Rejected
            Note over BE,LW: Nothing is emitted
        end
    end
    end

    rect rgb(235, 245, 245)
    Note over HD,CL: PHASE 6 - Gallery, ZIP export, and closing
    GA->>BE: Open Gallery (Approved & own photos)
    BE-->>GA: Photos this Guest may view
    HD->>BE: Export album
    BE->>CL: Fetch the exportable images (httpx)
    BE-->>HD: ZIP file (streamed from RAM)
    HD->>BE: Close event
    end
```

---

### 6. Non-Functional Requirements

**Performed by:** Nguyễn Minh Hoàng | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Nguyễn Minh Hoàng

This section defines the quality attributes and constraints that SnapBooth must satisfy. These requirements cover applicable standards, performance, security, platform compatibility, usability, reliability, and maintainability.

#### 6.1. Applicable Standards

| ID | Requirement |
|---|---|
| **NFR-STD-01** | The system shall follow standard web development practices and use technologies compatible with modern web browsers. |
| **NFR-STD-02** | The user interface shall follow responsive web design principles to provide a consistent experience across desktop, tablet, and mobile devices. |
| **NFR-STD-03** | The system shall follow WCAG 2.1 Level AA guidelines where applicable, including readable text, sufficient color contrast, and accessible interface controls. |
| **NFR-STD-04** | The system shall follow OWASP security recommendations to reduce common web application vulnerabilities. |

#### 6.2. Performance Requirements

| ID | Requirement |
|---|---|
| **NFR-PER-01** | Under normal network conditions, the main pages shall finish loading within 3 to 5 seconds for at least 95% of requests. |
| **NFR-PER-02** | At least 95% of standard API requests, excluding file uploads and external AI processing, shall receive a response within 2 seconds under normal operating conditions. |
| **NFR-PER-03** | The system shall support at least 30 concurrent guests participating in the same event without significant degradation of the core photobooth functions. |
| **NFR-PER-04** | The system shall support uploading an image of up to 10 MB. Under a stable network connection with an upload speed of at least 7 Mbps, the upload should complete within 10 seconds. |
| **NFR-PER-05** | The AI Concept Advisor should return its recommendations within 5 seconds under normal external API conditions. If the external AI service is unavailable or slow, the system shall provide appropriate feedback instead of becoming unresponsive. |

#### 6.3. Security Requirements

| ID | Requirement |
|---|---|
| **NFR-SEC-01** | All communication between the client and production server shall use HTTPS to protect data in transit. |
| **NFR-SEC-02** | Host and Admin passwords shall be stored using secure password hashing. Plain-text passwords shall never be stored. |
| **NFR-SEC-03** | The system shall enforce role-based access control for Hosts, Guests, and Admins. Users shall only access functions and data permitted by their roles. |
| **NFR-SEC-04** | Guests shall only be able to join an event and access its album through a valid QR code or event code. They shall not be able to access unrelated events or Host management functions. |
| **NFR-SEC-05** | The system shall validate uploaded files, including file type and file size, to reduce the risk of malicious or invalid uploads. |
| **NFR-SEC-06** | The system shall validate user input and handle errors without exposing passwords, API keys, tokens, database details, or other sensitive system information. |
| **NFR-SEC-07** | API keys, credentials, and other secrets shall be stored securely and shall not be committed to the source code repository. |
| **NFR-SEC-08** | Hosts shall be able to review and approve or reject submitted photos. Admins shall have the necessary permissions to remove violating content and manage reported content. |

#### 6.4. Platform Requirements

| ID | Requirement |
|---|---|
| **NFR-PLT-01** | SnapBooth shall be accessible through modern versions of Google Chrome, Mozilla Firefox, Microsoft Edge, and Apple Safari. |
| **NFR-PLT-02** | The system shall support desktop, tablet, and mobile devices running common operating systems, including Windows, macOS, Android, and iOS. |
| **NFR-PLT-03** | The photobooth camera feature shall work in browsers that support web camera access. Users must grant camera permission before capturing photos. |
| **NFR-PLT-04** | The system shall require an active internet connection for event access, photo uploads, shared album synchronization, and other server-dependent functions. |
| **NFR-PLT-05** | The system shall support downloading photos in JPG or PNG format. |

#### 6.5. Usability Requirements

| ID | Requirement |
|---|---|
| **NFR-USA-01** | Guests shall be able to access an event by scanning its QR code or entering its event code without creating an account. |
| **NFR-USA-02** | The guest photobooth workflow shall provide clear and understandable steps for joining an event, granting camera permission, capturing photos, editing photos, and submitting them to the event album. |
| **NFR-USA-03** | Important actions, including capturing, retaking, editing, and downloading photos, shall have clearly identifiable controls. |
| **NFR-USA-04** | The interface shall display clear feedback for important operations, including successful uploads, failed uploads, invalid event codes, and denied camera permissions. |
| **NFR-USA-05** | The interface shall maintain a consistent layout and interaction style across the supported device sizes. |

#### 6.6. Reliability and Availability Requirements

| ID | Requirement |
|---|---|
| **NFR-REL-01** | The system shall provide an understandable error message when a photo upload fails and allow the user to retry the operation. |
| **NFR-REL-02** | A temporary failure of the external AI service shall not prevent users from accessing the core photobooth, editing, and album functions. |
| **NFR-REL-03** | The system shall preserve successfully submitted photos and their associated event information during normal operation. |
| **NFR-REL-04** | If a user loses network connectivity during an operation, the system shall inform the user of the failure and provide an appropriate recovery action when possible. |
| **NFR-REL-05** | The system shall prevent unauthorized or invalid operations from corrupting event and album data. |

#### 6.7. Maintainability Requirements

| ID | Requirement |
|---|---|
| **NFR-MNT-01** | The source code shall be organized into modular components to make implementation, debugging, and future modification easier. |
| **NFR-MNT-02** | The frontend and backend shall follow consistent API contracts to reduce integration problems between modules. |
| **NFR-MNT-03** | The system shall handle errors consistently and provide useful diagnostic information for developers without exposing sensitive information to users. |
| **NFR-MNT-04** | Core workflows, including authentication, event management, guest access, photo capture, photo moderation, and AI integration, shall be covered by appropriate tests. |
| **NFR-MNT-05** | Code changes shall follow the team's code standards and be reviewed before being merged into the main development branch.

---

## C - Spec Kit Initialization

*(This section will contain the evidence of Spec Kit initialization, including the generated `constitution.md`, initialization artifacts under `/src`, and team training logs with completion screenshots.)*

---

## D - AI Usage Report and Weekly Report

**Performed by:** Nguyễn Minh Hoàng, Phạm Nguyễn Thanh Tùng | **Reviewed by:** Phạm Lâm Quyền | **Edited by:** Nguyễn Minh Hoàng, Phạm Nguyễn Thanh Tùng

### 1. Jira Task Management Evidence (Sprint 2)

All project activities for Sprint 2 (PA2)—encompassing project planning, vision document drafting, risk management, non-functional requirements specification, Spec Kit initialization & training, and architecture spikes—were tracked dynamically on our team's Atlassian Jira Scrum Board at [phamlamquyen1707.atlassian.net](https://phamlamquyen1707.atlassian.net).

Each task is defined with an explicit single assignee, a designated peer reviewer, story point estimation, start date, and deadline.

#### 1.1. Jira Scrum Board (Sprint 2)

![Jira Scrum Board - Sprint 2](./image.png)

*Figure 1. SnapBooth Sprint 2 Active Scrum Board showing task distribution across To Do, In Progress, and Done.*

#### 1.2. Jira Product Backlog (Sprint 2)

![Jira Product Backlog - Sprint 2](./image1.png)

*Figure 2. SnapBooth Sprint 2 Backlog showing task breakdown (SB-11 to SB-25), assignees, and sprint status.*

---

### 2. AI Usage Report

In accordance with course guidelines, the team actively leveraged educational AI coding and writing assistants (including GitHub Copilot, Cursor, and Google Antigravity / Gemini CLI) to support brainstorming, boilerplate generation, and Markdown structuring during Sprint 2. All AI outputs were rigorously reviewed, edited, and verified by human team members.

| Date | Tool Used | Purpose / Context | Prompt Summary | Output Assessment & Human Modification | Team Member |
|---|---|---|---|---|---|
| **2026-10-27** | Antigravity (Gemini) | Section A Project Plan outline & Scrum schedule | "Draft initial structure for PA2 project plan based on PA1 proposal and Scrum guidelines" | Provided standard Scrum outline. Team manually customized sprint dates, member RACI matrix, and 5 risk items. | Phạm Nguyễn Thanh Tùng |
| **2026-10-28** | Cursor | Vision Document Problem & Position statements | "Generate 4-part Problem Statement and 6-part Product Position tables for SnapBooth" | Generated base tables. Team refined the differentiation against Kululu and PhotoXinhh. | Phạm Lâm Quyền |
| **2026-10-29** | GitHub Copilot | Non-Functional Requirements formulation | "Formulate quantifiable performance and security requirements for a web photobooth" | Provided draft NFRs. Team refined page load times (< 3-5s), 30 concurrent users, and Cloudinary upload limits. | Nguyễn Minh Hoàng |
| **2026-10-30** | Antigravity | Workflow diagram generation | "Create Mermaid flowchart for guest photobooth capture and sequence diagram for moderation" | Produced valid Mermaid diagrams. Team audited and corrected decision nodes and visibility rules. | Phan Ngọc Duy |
| **2026-11-01** | Cursor | Project Constitution formatting | "Format project constitution including FastAPI backend and React Vite frontend standards" | Generated initial rules. Team updated with specific browser constraints (iOS Safari video flags, canvas tainting, Wake Lock API). | Trần Quang Minh |

---

### 3. Weekly Scrum Meetings & Retrospective

The team maintained strict adherence to the Scrum framework throughout the 2-week Sprint 2 cycle, holding four official Scrum ceremonies.

#### 3.1. Sprint Planning Meeting Minutes
- **Date & Time:** October 27, 2026 — 20:00 - 21:30 (Online via Google Meet)
- **Members Present:** All 5 members (Tùng, Minh, Quyền, Duy, Hoàng)
- **Meeting Objectives:**
  - Review official PA2-2026 requirements and assignment rubric.
  - Define Sprint 2 Goal: Complete Project Plan (Section A), Vision Document (Section B), Spec Kit Initialization & Training (Section C), and Weekly Reports (Section D).
  - Break down project deliverables into concrete Jira issues (SB-11 to SB-25) and assign single owners and reviewers.
  - Agree on technical spikes for WebRTC camera access and Groq API intent extraction.

#### 3.2. Weekly Scrum Standup 1
- **Date & Time:** October 31, 2026 — 21:00 - 21:45
- **Members Present:** All 5 members
- **Status Updates:**
  - **Tùng (Project Manager):** Completed initial draft of Section A (Project Plan, RACI matrix, 5-stage build roadmap). Next: refine Section A with reviewer feedback. Blocker: None.
  - **Minh (Frontend Lead):** Finalized frontend tech stack document (React + Vite + Tailwind + Fabric.js). Next: WebRTC camera testing spike. Blocker: none.
  - **Quyền (Backend Developer):** Drafted Sections 1–3 of Vision Document and initialized Spec Kit constitution. Next: review constitution with Duy. Blocker: None.
  - **Duy (Backend Lead):** Drafted refined Section 5 features and evaluated Groq API JSON extraction SDK. Next: finalize feature descriptions. Blocker: None.
  - **Hoàng (Full-Stack Developer):** Drafted Non-Functional Requirements (Section 6). Next: assist with Jira backlog maintenance and Section D documentation. Blocker: None.

#### 3.3. Weekly Scrum Standup 2
- **Date & Time:** November 04, 2026 — 20:30 - 21:15
- **Members Present:** All 5 members
- **Status Updates:**
  - **Tùng:** Integrated frontend and backend design assumptions into Section 2.4. Coordinated team Spec Kit training video reviews.
  - **Minh & Hoàng:** Verified Fabric.js v6 canvas export behavior and documented canvas taint avoidance (`crossOrigin="anonymous"`).
  - **Quyền & Duy:** Validated PostgreSQL schema models and updated Project Constitution with strict Pydantic model requirements.
  - **All Members:** Completed Spec Kit self-training tutorials and compiled screenshot evidence.

#### 3.4. Sprint Review & Retrospective Meeting
- **Date & Time:** November 08, 2026 — 20:00 - 21:30
- **Members Present:** All 5 members
- **Sprint Outcome Evaluation:**
  - **What went well:** All PA2 sections (Project Plan, Vision Document, Spec Kit setup, and Weekly Reports) were completed on schedule. Cross-functional collaboration between frontend and backend leads established clear API contracts.
  - **What went wrong / Challenges:** Differing browser policies on iOS Safari (video autoplay restrictions and canvas tainting) required additional investigation and explicit documentation in the constitution.
  - **Root Causes:** Mobile browser security sandbox restrictions for camera media and cross-origin images.
  - **Improvements for Sprint 3 (PA3):** Begin functional group implementation early using Spec Kit; establish automated linting and formatting pre-commit hooks; ensure all team members test use-case prototypes on real physical devices.
