# Changes Log — PA3-2026 Submission

**CS300 / CSC13002 — Introduction to Software Engineering**\
**Project Assignment 3 (PA3-2026)**\
**Team:** Group 03\
**Project:** SnapBooth

---

## 1. Overview

This document tracks all modifications, refinements, and additions made to **Section A (Revised Project Plan)** and **Section B (Detailed Vision Document)** in the **PA3-2026** submission compared to the **PA2-2026** baseline. Because formal Teaching Assistant (TA) feedback on PA2 had not yet been received at the time of Sprint 3 execution, these revisions reflect the team's **internal self-review** of PA2 gaps alongside Sprint 3 implementation actuals and Sprint 4–5 planning decisions.

---

## 2. Revisions to Section A — Revised Project Plan

**Performed by:** Phạm Nguyễn Thanh Tùng | **Reviewed by:** Trần Quang Minh, Phan Ngọc Duy | **Edited by:** Phạm Nguyễn Thanh Tùng

| Item / Section Affected | PA2 Version (Previous) | PA3 Version (Revised) | Rationale & Self-Review Improvement |
|---|---|---|---|
| **Section A.1 — Revision Overview** | General introduction to Scrum roadmap. | Added explicit Sprint 3 scope summary selecting **Feature 4 (Camera Capture)** for PA3 end-to-end delivery. | Clarifies exact PA3 implementation deliverable and tracks evolution since PA2. |
| **Section A.2 — Build & Release Plan** | Covered only `Build v0.1` to `Build v0.3` (first week of Sprint 3); `v0.4` and `v0.5` deferred. | Completed full semester release roadmap adding **`Build v0.4` (Sprint 4: Photo Editor & Event Album/Live Wall)** and **`Build v0.5` (Sprint 5: AI Advisor, ZIP Export, Admin & QA)**. | Resolves the PA2 deferral note by establishing concrete release milestones and quality gates for Sprint 4 and Sprint 5. |
| **Section A.3.1 — Team Module Ownership** | High-level role descriptions (PM, FE Lead, BE Lead, etc.). | Added explicit **Team Module Ownership Matrix** mapping all 5 members to Features 1–10 and AI Concept Advisor. | Establishes unambiguous per-feature accountability across Frontend and Backend tiers. |
| **Section A.3.2 — Sprint 3–5 Task Plan** | Listed only `SB-58`–`SB-64` (first week of Sprint 3); Section 4.2 was left as a deferral statement. | Updated Sprint 3 status (`SB-58`–`SB-64`, `SB-69`–`SB-71`, `SB-88`–`UC12`, Feature 4 Camera Capture) and scheduled **Sprint 4 (`Feature 6: Photo Editor` & `Feature 8: Event Album/Gallery`)** and **Sprint 5** packages. | Eliminates the PA2 planning gap and locks in the two Functional Groups for PA4. |
| **Section A.4 — Risk Management Plan** | Listed 5 risks (`RSK-01` to `RSK-05`). | Added **`RSK-06` (WebSocket & Upload Concurrency in Event Album)** and **`RSK-07` (HTTPS Enforcement for Mobile Camera Capture)**. | Addresses real technical risks encountered during Sprint 3 WebRTC camera work and Sprint 4 real-time Socket.IO planning. |

---

## 3. Revisions to Section B — Detailed Vision Document

**Performed by:** Phạm Lâm Quyền, Phan Ngọc Duy, Nguyễn Minh Hoàng | **Reviewed by:** Phạm Nguyễn Thanh Tùng | **Edited by:** Phạm Lâm Quyền, Phan Ngọc Duy, Nguyễn Minh Hoàng

| Item / Section Affected | PA2 Version (Previous) | PA3 Version (Revised) | Rationale & Self-Review Improvement |
|---|---|---|---|
| **Section B.2.2 — Direct User Roles & Personas** | User Summary table listed only **Host** and **Guest**, omitting **System Admin**. | Added **System Admin** explicitly to the Direct User Roles & Personas table with authentication model (`role='admin'`) and governance scope (`UC12`). | Fixes inconsistency between Stakeholder Summary/Features (which included Admin) and User Summary in PA2. |
| **Section B.3 — Alternatives & Competitor Analysis** | Listed all SnapBooth capabilities as `"Planned"` in the comparison matrix. | Updated SnapBooth column to reflect actual Sprint 3 status: **Implemented (BE)** (`SB-63` QR/Session) and **Implemented in Sprint 3** (Camera Capture), while keeping Sprint 4–5 items clearly tagged. | Keeps competitive positioning accurate and up to date with engineering progress. |
| **Section B.4 — Target User Environments** | Described Host, Guest, Dev, and External Service environments in general bullets. | Structured into **Mobile-First Web (`Guest`)**, **Desktop/Tablet Web (`Host/Admin`)**, **`16:9` Venue Projector (`Live Photo Wall`)**, and **Cloud Server (`Zero Local Disk`)** with explicit browser/API constraints (`playsInline`, `HTTPS`, `Screen Wake Lock`, CORS). | Improves technical precision and directly supports Use-Case preconditions (`UC01`–`UC12`). |
| **Section B.5 — Detailed Product Functional Requirements** | Described 10 Functional Groups + AI Feature in prose paragraphs without Use-Case IDs or delivery phase tags. | Consolidated into a traceable table mapping every Functional Group to **`UC01`–`UC12`** and its exact **Delivery Phase (`PA3`, `PA4`, `PA5`)**, incorporating finalized operational rules (`5MB` asset limit, max `20 stickers`, max `3 retakes`, `< 500ms` takedown). | Establishes full end-to-end traceability between Vision requirements, Use Cases, and Sprint plans. |
| **Section B.6 — Detailed Non-Functional Requirements** | Listed `NFR-STD`, `NFR-PER`, `NFR-SEC`, `NFR-PLT`, `NFR-USA`. | Preserved all baseline PA2 NFRs and added **`NFR-PER-06`** (Live Photo Wall `< 2s` display latency & `< 500ms` emergency takedown) plus `session_revision` revocation detail in **`NFR-SEC-03`**. | Aligns Vision NFRs with the measurable SLAs defined in the Sprint 3 Use-Case Specifications (`UC07`, `UC10`, `UC12`). |
