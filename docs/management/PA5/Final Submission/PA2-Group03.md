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
  - [Team Member Spec Kit Training Logs & Evidence](#team-member-spec-kit-training-logs--evidence)
- [D - AI Usage Report and Weekly Report](#d---ai-usage-report-and-weekly-report)
  - [1. Jira Task Management Evidence (Sprint 2)](#1-jira-task-management-evidence-sprint-2)
  - [2. AI Usage Report](#2-ai-usage-report)

---

## A - Project Plan

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Trần Quang Minh, Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Introduction

SnapBooth is a lightweight, browser-based digital photobooth and collaborative album platform designed for events such as weddings, birthday parties, and corporate gatherings. By eliminating the high costs and physical queues of traditional photobooth kiosks, SnapBooth allows attendees to simply scan an event QR code, capture multi-shot photo strips directly in their mobile browser, personalize them with stickers, frames, and an intent-driven **AI Concept Advisor**, and instantly sync their captures to a shared, host-moderated live event gallery.

Adopting the Scrum agile methodology, this Project Plan establishes the engineering roadmap for the semester. It outlines project goals, functional scope, technical constraints, team roles, risk mitigations, a phased build strategy, and sprint schedules aligned with course milestones (PA1 through PA5).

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

Project deliverables are systematically organized across the 5 Scrum Sprints (corresponding to course assignments PA1 through PA5). Each deliverable is produced in Markdown format, with diagrams modeled in Mermaid syntax, accompanied by PDF conversions, version-controlled source code, and recorded video/live demonstrations.

The master schedule of official project deliverables is summarized below:

| Deliverable ID | Deliverable Title | Associated Sprint | Format / Artifacts | Description & Acceptance Criteria |
|---|---|:---:|---|---|
| **DEL-01** | Project Proposal & Survey | Sprint 1 (PA1) | Markdown (`PA1-Group03.md`), PDF | Problem identification, market survey comparing SnapBooth against PhotoXinhh and Kululu, team working contract, and development toolchain setup. |
| **DEL-02** | Initial Project Plan | Sprint 2 (PA2) | Markdown (`PA2-Group03.md`), PDF | Foundational engineering plan detailing team roles, 5-point risk management protocol, Scrum sprint structure, software build plan, and Sprint 2/3 task allocations. |
| **DEL-03** | Initial Vision Document | Sprint 2 (PA2) | Markdown (`PA2-Group03.md`), PDF | Problem and product positioning statements, stakeholder/user profiles, 10 detailed functional group specifications with Mermaid workflows, and quantifiable NFRs. |
| **DEL-04** | Spec Kit Setup & Training | Sprint 2 (PA2) | Markdown, `.specify/`, Screenshot Logs | Setup of GitHub Spec Kit repository structure, generation of `constitution.md`, and individual training logs with Q&A completions for all 5 team members. |
| **DEL-05** | Sprint 2 Governance & AI Report | Sprint 2 (PA2) | Markdown (`weekly_report.md`), PDF | Minutes for Sprint Planning, 2 Weekly Scrum standups, Sprint Review & Retrospective, active Jira board/backlog screenshots, and transparent AI tool interaction logs. |
| **DEL-06** | Revised Plan & Vision | Sprint 3 (PA3) | Markdown, PDF, `Changes.md` | Refined Project Plan and Vision Document incorporating teaching assistant (TA) feedback from PA2, accompanied by a mandatory cumulative `Changes.md` file. |
| **DEL-07** | Use-Case Model & Specifications | Sprint 3 (PA3) | Markdown, Mermaid, UI Mockups | Comprehensive system Use-Case diagrams in Mermaid covering all functional groups, formal specifications (preconditions, basic/alternative flows, postconditions), and UI prototypes for each use case. |
| **DEL-08** | Functional Group 1 Implementation | Sprint 3 (PA3) | Source Code, Spec Kit files, YouTube Link | End-to-end full-stack implementation (UI, API/logic, database persistence) of 1 functional group driven by Spec Kit, accompanied by a narrated video demonstration on YouTube. |
| **DEL-09** | Sprint 3 Governance & AI Report | Sprint 3 (PA3) | Markdown, PDF, Jira Logs | Complete Scrum ceremony logs for Sprint 3, Jira sprint burndown/completion evidence, and AI assistance records. |
| **DEL-10** | Revised Use-Case Specifications | Sprint 4 (PA4) | Markdown, PDF, `Changes.md` | Updated use-case specifications addressing PA3 TA feedback, aligned with implemented features and documented in `Changes.md`. |
| **DEL-11** | Software Architecture & Deployment | Sprint 4 (PA4) | Markdown, Mermaid Diagrams | C4 Model architecture diagrams (Level 1 System Context, Level 2 Container, Level 3 Component) and Deployment Infrastructure diagram in Mermaid with tech stack descriptions. |
| **DEL-12** | Functional Groups 2 & 3 Implementation | Sprint 4 (PA4) | Source Code, Spec Kit files, Generated Tests, YouTube Link | Full-stack end-to-end implementation of 2 additional functional groups following Spec Kit, including generated test cases and a narrated video demonstration on YouTube. |
| **DEL-13** | Sprint 4 Governance & AI Report | Sprint 4 (PA4) | Markdown, PDF, Jira Logs | Scrum meeting minutes for Sprint 4, Jira sprint progress tracking, and AI usage documentation. |
| **DEL-14** | Test Plan & Functional Test Suite | Sprint 5 (PA5) | Markdown, PDF, Test Logs | Formal test plan and at least 50 detailed functional test cases across 5 use cases (including AI validation), test execution logs, and defect bug reports. |
| **DEL-15** | Final Integrated Product & Live Demo | Sprint 5 (PA5) | Working Software, Live Oral Demo | Fully functional SnapBooth release delivering all 10 functional groups and AI advisor; 15-minute live oral team demonstration showcasing key user journeys. |
| **DEL-16** | Reflective Report & Final Archive | Sprint 5 (PA5) | Markdown, PDF, `PA5-Group03.zip` | Team retrospective, Spec Kit evaluation, AI tool impact analysis, course SDLC feedback, individual reflections, and consolidated project archive containing all PA documents and complete source code. |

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

#### 4.1. Detailed Tasks for Upcoming Sprint: Sprint 3 (PA3)

**Sprint 3 Duration:** November 08, 2026 – November 25, 2026\
*(Note: As planned in the team's engineering roadmap, initial coding work items span from the final days of Sprint 2 directly into the first week of Sprint 3 to accelerate implementation.)*

**Sprint Goal:**
- Implement foundational frontend user interfaces: Landing Page, Login Page, Registration Page, and Forgot Password Page.
- Implement core backend domain services: Account Authentication middleware, Photobooth Session & Event Management, and Sticker & Asset Management.
- Execute Spec Kit specification workflows, construct detailed Use-Case specifications, and design interactive Figma UI prototypes for PA3.

In accordance with course guidelines, all project activities—including coding implementation, tooling configuration, and reviews—are logged as valid tasks. Each task is performed by one designated member and reviewed by another member:

| Task Key | Task Summary | Performed By | Reviewed By | Due Date |
|---|---|---|---|:---:|
| **SB-58** | [Code][FE] Tạo Landing Page | Trần Quang Minh | Nguyễn Minh Hoàng | 2026-11-08 |
| **SB-59** | [Code][FE] Tạo Log In Page | Trần Quang Minh | Nguyễn Minh Hoàng | 2026-11-08 |
| **SB-60** | [Code][FE] Tạo Register Page | Trần Quang Minh | Nguyễn Minh Hoàng | 2026-11-08 |
| **SB-61** | [Code][FE] Tạo Forgot Password Page | Trần Quang Minh | Nguyễn Minh Hoàng | 2026-11-08 |
| **SB-62** | [Code][BE] Account Authentication | Phạm Nguyễn Thanh Tùng | Phạm Lâm Quyền | 2026-11-10 |
| **SB-63** | [Code][BE] Photobooth Session & Event Management | Phạm Nguyễn Thanh Tùng | Phạm Lâm Quyền | 2026-11-10 |
| **SB-64** | [Code][BE] Sticker & Asset Management | Phan Ngọc Duy | Phạm Lâm Quyền | 2026-11-10 |

##### Sprint 2 (PA2) Completed Foundation Tasks:

Prior to transitioning into Sprint 3, the team successfully executed all foundational Sprint 2 planning, vision documentation, and Spec Kit initialization tasks:

| Task Key | Task Summary | Performed By | Reviewed By | Due Date |
|---|---|---|---|:---:|
| **SB-22** | Write intro, overview, assumptions | Phạm Nguyễn Thanh Tùng | Trần Quang Minh, Phan Ngọc Duy | 2026-11-01 |
| **SB-23** | Write Risk Management | Phạm Nguyễn Thanh Tùng | Trần Quang Minh, Phan Ngọc Duy | 2026-11-01 |
| **SB-24** | Write scrum structure and build plan | Phạm Nguyễn Thanh Tùng | Trần Quang Minh, Phan Ngọc Duy | 2026-11-01 |
| **SB-25** | Write problem and product position | Phạm Lâm Quyền | Phạm Nguyễn Thanh Tùng | 2026-11-01 |
| **SB-26** | Write stakeholders and competition | Phạm Lâm Quyền | Phạm Nguyễn Thanh Tùng | 2026-11-01 |
| **SB-27** | Write product features | Phan Ngọc Duy | Phạm Nguyễn Thanh Tùng | 2026-11-01 |
| **SB-28** | Draw workflow diagram | Trần Quang Minh | Phạm Nguyễn Thanh Tùng | 2026-11-01 |
| **SB-29** | Write Non-functional Requirements | Nguyễn Minh Hoàng | Phạm Nguyễn Thanh Tùng | 2026-11-01 |
| **SB-31** | Learn Speckit | Every member | Phạm Nguyễn Thanh Tùng | 2026-11-02 |

---

#### 4.2. Planned Tasks for Later Sprints

In accordance with official PA2-2026 guidelines (*"In this PA2-2026, the project plan is NOT required to be fully complete. Your team should provide all relevant information available at this stage. The plan will be revised in PA3-2026."*), the project plan currently focuses exclusively on the available and committed work items spanning from the final days of Sprint 2 into the first week of Sprint 3 (`SB-58` through `SB-64` detailed in Section 4.1).

Detailed task assignments and work packages for the remainder of Sprint 3, as well as for later sprints (Sprint 4 and Sprint 5), will be systematically planned, updated, and submitted in **PA3-2026** after receiving formal teaching assistant (TA) review and feedback.

---

#### 4.3. Build and Release Plan

In alignment with course instructions, the team specifies the software build plan covering all relevant information available at this stage, up to the first week of Sprint 3. Subsequent build milestones will be revised in PA3-2026:

| Build Version | Release Milestone | Target Date | Target Features & Functional Scope | Testing & Quality Gate Focus |
|---|---|:---:|---|---|
| **Build v0.1** | Repository Scaffold | Sprint 1 (2026-10-25) | Monorepo structure, development environment setup, base `.gitignore`, and initial documentation hierarchy. | Toolchain verification, linter/formatter execution, clean repository clone check. |
| **Build v0.2** | Spec Kit Workspace & Foundation | Sprint 2 (2026-11-09) | Spec Kit integration, project constitution (`constitution.md`), Jira backlog configuration, and architecture spikes. | Spec Kit template verification, cross-browser WebRTC camera access validation, team training sign-off. |
| **Build v0.3** | Core Feature Integration | Sprint 3 (First Week: 2026-11-10) | **Initial Application Modules (`SB-58`–`SB-64`):** Frontend Landing, Login, Register, Forgot Password pages, and Backend Authentication, Session Management, and Asset Services. | Component rendering validation, API endpoint contract tests, guest/host authentication flow verification. |

*Note: In accordance with PA2-2026 instructions, build specifications for later sprints (Sprint 4 and Sprint 5) are not finalized at this stage and will be formally incorporated into the revised Project Plan in PA3-2026.*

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

**Performed by:** All members | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Nguyễn Thanh Tùng

### Team Member Spec Kit Training Logs & Evidence

#### 1. Phạm Nguyễn Thanh Tùng (Project Manager / Full-Stack)

![Spec Kit Training Evidence - Phạm Nguyễn Thanh Tùng](../../PA2/images/speckit_Tung.png)

---

#### 2. Trần Quang Minh (Frontend Lead)

![Spec Kit Training Evidence - Trần Quang Minh](../../PA2/images/speckit_Minh.png)

---

#### 3. Phạm Lâm Quyền (Backend Developer)

![Spec Kit Training Evidence - Phạm Lâm Quyền](../../PA2/images/speckit_Quyen.png)

---

#### 4. Phan Ngọc Duy (Backend Lead & AI Specialist)

![Spec Kit Training Evidence - Phan Ngọc Duy](../../PA2/images/speckit_Duy.png)

---

#### 5. Nguyễn Minh Hoàng (Full-Stack Developer)

![Spec Kit Training Evidence - Nguyễn Minh Hoàng (Part 1)](../../PA2/images/speckit_Hoang1.png)

![Spec Kit Training Evidence - Nguyễn Minh Hoàng (Part 2)](../../PA2/images/speckit_Hoang2.png)

---

## D - AI Usage Report and Weekly Report

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng

### 1. Jira Task Management Evidence (Sprint 2)

All project activities for Sprint 2 (PA2)—encompassing project planning, vision document drafting, risk management, non-functional requirements specification, Spec Kit initialization & training, and architecture spikes—were tracked dynamically on our team's Atlassian Jira Scrum Board at [phamlamquyen1707.atlassian.net](https://phamlamquyen1707.atlassian.net).

#### 1.1. Jira Scrum Board (Sprint 2)

![Jira Scrum Board - Sprint 2](../../PA2/images/jira_board.png)

*Figure 6. SnapBooth Sprint 2 Active Scrum Board showing task distribution across To Do, In Progress, and Done.*

#### 1.2. Jira Product Backlog - Sprint 2 Completed Tasks

![Jira Product Backlog - Sprint 2 (Part 1)](../../PA2/images/jira_backlog1.png)

*Figure 7. SnapBooth Sprint 2 Backlog showing completion of foundational documentation, vision drafting, and Spec Kit setup tasks.*

#### 1.3. Jira Product Backlog - Sprint 2 Wrap-up & Sprint 3 Coding Kickoff

![Jira Product Backlog - Sprint 2 (Part 2)](../../PA2/images/jira_backlog2.png)

*Figure 8. SnapBooth Sprint 2 Backlog showing planning items, review milestones, and upcoming Sprint 3 kickoff tasks (SB-58 to SB-64).*

---

### 2. AI Usage Report

##### Evidence 1: Repository Structure Analysis & Spec Kit Setup Guidance
- **User / Member:** Phạm Nguyễn Thanh Tùng (Project Manager)
- **Usage:** AI was used to help set up specify structure and constitution.md


![AI Usage - Repository Structure Analysis & Spec Kit Setup](../../PA2/images/AI_Tung1.png)

---

##### Evidence 2: Scrum Meeting Status Reports Synchronization
- **User / Member:** Phạm Nguyễn Thanh Tùng (Project Manager)
- **Usage:** AI was used to help mass update and modify tasks

![AI Usage - Updating Scrum Standup Reports](../../PA2/images/AI_tung2.png)
---

