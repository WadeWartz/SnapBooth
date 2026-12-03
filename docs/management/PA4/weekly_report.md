# Weekly Report — Sprint 4

**Course:** CS300 / CSC13002 — Introduction to Software Engineering  
**Project:** SnapBooth  
**Team:** Group 03  
**Sprint:** Sprint 4 (Duration: 23/11/2026 – 05/12/2026)  
**Methodology:** Scrum Framework  

---

## 1. Sprint Planning Meeting

- **Date:** 24/11/2026
- **Location / Platform:** Google Meet
- **Team Members Present:**
  - Phạm Nguyễn Thanh Tùng
  - Trần Quang Minh
  - Phan Ngọc Duy
  - Phạm Lâm Quyền
  - Nguyễn Minh Hoàng
- **Team Members Absent:** None

### 1.1. Sprint Goal
- Revise the Use-Case Model and Use-Case Specifications (`UC01`–`UC12`) based on PA3 TA feedback and track all revisions in `Changes.md` (`PA4-A`).
- Document the full project Tech Stack and C4 Architecture Diagrams — Level 1 System Context (`PA4-B`), Level 2 Container & Level 3 Frontend/Backend Component Diagrams (`PA4-C`), and Deployment Diagram (`PA4-D`) — verified 100% against actual source code.
- Implement **2 Functional Groups end-to-end** using **Spec Kit**: **Feature 5 (Layout & Frame Selection)** and **Feature 6 (Photo Editor)**, along with Spec Kit-generated tests and a narrated YouTube demo video (`PA4-E`).
- Compile Sprint 4 Weekly Report, AI Usage Report, Git log, and final `PA4-Group03.zip` package (`PA4-F`).

### 1.2. Backlog Prioritization & Task Assignment
The team reviewed the Sprint 4 backlog (`27 work items`) and assigned due dates and owners in Jira:

| Task Key | Task Summary | Assignee | Due Date |
|---|---|---|---|
| `SB-132` | Sprint Planning | Phạm Nguyễn Thanh Tùng | Nov 24 |
| `SB-133` | Scrum Meeting 1 | Phạm Nguyễn Thanh Tùng | Nov 29 |
| `SB-111` | [PA4-A] Revise Use-Case Model and Use-Case Specifications (2nd Submission) | Phạm Nguyễn Thanh Tùng | Nov 30 |
| `SB-112` | [PA4-A] Create Changes.md Tracking PA3-to-PA4 Revisions | Phạm Nguyễn Thanh Tùng | Nov 30 |
| `SB-113` | [PA4-B] Document Project Tech Stack Across All Layers | Phạm Lâm Quyền | Dec 1 |
| `SB-114` | [PA4-B] Draw and Explain C4 Level 1 System Context Diagram (Mermaid) | Phạm Lâm Quyền | Dec 1 |
| `SB-115` | [PA4-C] Draw and Explain C4 Level 2 Container Diagram (Mermaid) | Phan Ngọc Duy | Dec 1 |
| `SB-116` | [PA4-C] Draw and Explain C4 Level 3 Frontend Component Diagram (Mermaid) | Trần Quang Minh | Dec 2 |
| `SB-117` | [PA4-C] Draw and Explain C4 Level 3 Backend Component Diagram (Mermaid) | Nguyễn Minh Hoàng | Dec 2 |
| `SB-118` | [PA4-C] Verify Architecture Diagrams Consistency Against Source Code | Phạm Nguyễn Thanh Tùng | Dec 1 |
| `SB-119` | [PA4-D] Draw and Explain Deployment Diagram (Mermaid) | Phan Ngọc Duy | Dec 1 |
| `SB-136` | [PA4-E] Run Spec Kit Workflow for Feature 5 (Layout & Frame Selection) | Nguyễn Minh Hoàng | Nov 30 |
| `SB-137` | [PA4-E] Implement Frames & Layouts Backend API (Feature 5) | Nguyễn Minh Hoàng | Nov 30 |
| `SB-138` | [PA4-E] Implement Layout & Frame Selection UI (Feature 5) | Trần Quang Minh | Nov 30 |
| `SB-139` | [PA4-E] Integrate Layout & Frame Selection End-to-End and Collect Spec Kit Tests (Feature 5) | Nguyễn Minh Hoàng | Nov 30 |
| `SB-145` | [Code] Complete Feature 5: Layout & Frame Selection | Nguyễn Minh Hoàng | Nov 30 |
| `SB-140` | [PA4-E] Run Spec Kit Workflow for Feature 6 (Photo Editor) | Nguyễn Minh Hoàng | Nov 30 |
| `SB-141` | [PA4-E] Implement Photo Editor Upload & Persistence Backend API (Feature 6) | Nguyễn Minh Hoàng | Nov 30 |
| `SB-142` | [PA4-E] Implement Fabric.js Canvas Photo Editor UI (Feature 6) | Trần Quang Minh | Nov 30 |
| `SB-143` | [PA4-E] Integrate Photo Editor End-to-End and Collect Spec Kit Tests (Feature 6) | Nguyễn Minh Hoàng | Nov 30 |
| `SB-146` | [Code] Complete Feature 6: Photo Editor | Nguyễn Minh Hoàng | Nov 30 |
| `SB-144` | [PA4-E] Record and Upload Narrated YouTube Demo Video for PA4 Features | Nguyễn Minh Hoàng | Nov 30 |
| `SB-134` | Scrum Meeting 2 | Phạm Nguyễn Thanh Tùng | Dec 2 |
| `SB-129` | [PA4-F] Document Sprint 4 Weekly Report (4 Scrum Meetings and Jira Screenshots) | Phạm Nguyễn Thanh Tùng | Dec 3 |
| `SB-130` | [PA4-F] Compile Sprint 4 AI Usage Report | Phạm Nguyễn Thanh Tùng | Dec 3 |
| `SB-131` | [PA4-F] Export Git Log, Convert Markdown to PDF, and Package PA4-Group03.zip | Phạm Nguyễn Thanh Tùng | Dec 3 |
| `SB-135` | Sprint Review | Phạm Nguyễn Thanh Tùng | Dec 4 |

---

## 2. Weekly Scrum Meeting 1

- **Date:** 29/11/2026
- **Location / Platform:** Google Meet
- **Team Members Present:**
  - Phạm Nguyễn Thanh Tùng
  - Trần Quang Minh
  - Phan Ngọc Duy
  - Phạm Lâm Quyền
  - Nguyễn Minh Hoàng
- **Team Members Absent:** None

#### Status Reports:

##### 1. Phạm Nguyễn Thanh Tùng - Project Manager / Full-Stack
- **Completed Tasks (What have I done since last week?):**
  - `SB-132`: Sprint Planning (set up Sprint 4 schedule, due dates, and Jira tasks)
  - `SB-133`: Coordinated Scrum Meeting 1
  - Synchronized `Backend` and `main` branches and started reviewing PA3 TA feedback
- **To-Do Tasks (What will I do until next week?):**
  - `SB-111`: [PA4-A] Revise Use-Case Model and Use-Case Specifications (2nd Submission)
  - `SB-112`: [PA4-A] Create `Changes.md` tracking PA3-to-PA4 revisions
  - `SB-118`: [PA4-C] Verify architecture diagrams consistency against source code
  - `SB-129`, `SB-130`, `SB-131`, `SB-134`, `SB-135`: Sprint 4 reports, AI log, PDF export & packaging
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 2. Trần Quang Minh - Frontend Lead
- **Completed Tasks (What have I done since last week?):**
  - Designed UI architecture for Feature 5 (`LayoutFramePicker`) and Feature 6 (`Studio` / `Editor` with Fabric.js)
- **To-Do Tasks (What will I do until next week?):**
  - `SB-138`: [PA4-E] Implement Layout & Frame Selection UI (Feature 5)
  - `SB-142`: [PA4-E] Implement Fabric.js Canvas Photo Editor UI (Feature 6)
  - `SB-116`: [PA4-C] Draw and Explain C4 Level 3 Frontend Component Diagram (Mermaid)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 3. Nguyễn Minh Hoàng - Full-Stack Developer
- **Completed Tasks (What have I done since last week?):**
  - Reviewed PA3 Camera Capture feedback (`UC02`) and prepared Spec Kit specifications for Feature 5 & Feature 6
- **To-Do Tasks (What will I do until next week?):**
  - `SB-136`–`SB-137`, `SB-139`, `SB-145`: Spec Kit, Backend API (`/layouts`, `/frames`), integration & tests for Feature 5
  - `SB-140`–`SB-141`, `SB-143`, `SB-146`: Spec Kit, Backend API (`/photos`), integration & tests for Feature 6
  - `SB-144`: Record and upload narrated YouTube demo video
  - `SB-117`: [PA4-C] Draw and Explain C4 Level 3 Backend Component Diagram (Mermaid)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 4. Phan Ngọc Duy - Backend Lead
- **Completed Tasks (What have I done since last week?):**
  - Drafted initial C4 Level 2 Container Diagram and Deployment Diagram structure
- **To-Do Tasks (What will I do until next week?):**
  - `SB-115`: [PA4-C] Draw and Explain C4 Level 2 Container Diagram (Mermaid)
  - `SB-119`: [PA4-D] Draw and Explain Deployment Diagram (Mermaid)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 5. Phạm Lâm Quyền - Backend Developer
- **Completed Tasks (What have I done since last week?):**
  - Audited project dependencies across `package.json`, `requirements.txt`, and `config.py`
- **To-Do Tasks (What will I do until next week?):**
  - `SB-113`: [PA4-B] Document Project Tech Stack Across All Layers
  - `SB-114`: [PA4-B] Draw and Explain C4 Level 1 System Context Diagram (Mermaid)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

#### Actions (if any):
- Complete Feature 5 and Feature 6 end-to-end implementation on `Frontend` and `demo` branches and merge into `main` by `30/11`–`01/12`.
- Ensure all architecture diagrams (`PA4-B`, `PA4-C`, `PA4-D`) exclude unimplemented Sprint 5 services (`Groq`, `Socket.IO`) to match actual `main` source code.

#### Summary of the Meeting:
- All 27 Sprint 4 tasks were prioritized and assigned with explicit due dates on Jira.
- Frontend and Backend implementation of Feature 5 & Feature 6 is underway alongside Spec Kit artifact generation.

---

## 3. Weekly Scrum Meeting 2

- **Date:** 02/12/2026
- **Location / Platform:** Google Meet
- **Team Members Present:**
  - Phạm Nguyễn Thanh Tùng
  - Trần Quang Minh
  - Phan Ngọc Duy
  - Phạm Lâm Quyền
  - Nguyễn Minh Hoàng
- **Team Members Absent:** None

#### Status Reports:

##### 1. Phạm Nguyễn Thanh Tùng - Project Manager / Full-Stack
- **Completed Tasks (What have I done since last week?):**
  - `SB-111`, `SB-112`: Completed Revised Use-Case Specifications (`PA4-A`) and `Changes.md` (addressing PA3 TA feedback on `UC02`, `UC08`–`UC10`, `UC12`)
  - `SB-118`: Verified all architecture diagrams against merged `main` source code
  - Merged `Frontend` and `demo` branches into `main` (`2cbcd2b`)
- **To-Do Tasks (What will I do until next week?):**
  - `SB-134`: Finalize Scrum Meeting 2 minutes
  - `SB-129`, `SB-130`, `SB-131`, `SB-135`: Weekly Report, AI Usage Report, Git log, PDF export, and `PA4-Group03.zip` packaging
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - Minor merge conflicts in `router.py`, `photos.py`, and `EventPage.tsx` when merging `Frontend` and `demo` branches — resolved cleanly on `main`.

##### 2. Trần Quang Minh - Frontend Lead
- **Completed Tasks (What have I done since last week?):**
  - `SB-138`: Implemented Layout & Frame Selection UI
  - `SB-142`: Implemented Fabric.js Canvas Photo Editor UI (`Studio.tsx`, `Editor.tsx`, `AssetPicker.tsx`)
  - `SB-116`: Completed C4 Level 3 Frontend Component Diagram & descriptions
- **To-Do Tasks (What will I do until next week?):**
  - Support final UI/diagram cross-review before PDF export
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 3. Nguyễn Minh Hoàng - Full-Stack Developer
- **Completed Tasks (What have I done since last week?):**
  - `SB-136`–`SB-137`, `SB-139`, `SB-145`: Completed Spec Kit (`006-layout-frame-selection`), `layouts.py` API, integration & tests for Feature 5
  - `SB-140`–`SB-141`, `SB-143`, `SB-146`: Completed Spec Kit (`007-photo-editor`), photo persistence API, integration & tests for Feature 6
  - `SB-144`: Recorded and uploaded narrated YouTube demo video
  - `SB-117`: Completed C4 Level 3 Backend Component Diagram
- **To-Do Tasks (What will I do until next week?):**
  - Participate in Sprint Review & verify final PA4 submission package
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 4. Phan Ngọc Duy - Backend Lead
- **Completed Tasks (What have I done since last week?):**
  - `SB-115`: Completed C4 Level 2 Container Diagram (Mermaid) & specifications
  - `SB-119`: Completed Deployment Diagram (Mermaid) & infrastructure node specs
- **To-Do Tasks (What will I do until next week?):**
  - Review final integrated `PA4-Group03.md` sections
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 5. Phạm Lâm Quyền - Backend Developer
- **Completed Tasks (What have I done since last week?):**
  - `SB-113`: Documented Project Tech Stack Across All Layers
  - `SB-114`: Completed C4 Level 1 System Context Diagram (Mermaid) & narrative
- **To-Do Tasks (What will I do until next week?):**
  - Review `PA4-Group03.md` and `Changes.md` before final packaging
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

#### Actions (if any):
- Align C4 Level 2, Level 3 (FE & BE), Deployment Diagram, and Section A (`UC03`, `UC11`) with the newly merged `layouts.py`, `photos.py`, and `Fabric.js` code on `main`.
- Complete Section E, Section F (Weekly Report + AI Usage Report), Git log export, and Markdown-to-PDF conversion.

#### Summary of the Meeting:
- All coding (`SB-136`–`SB-146`) and architecture (`SB-111`–`SB-119`) deliverables are **Done** and integrated into `main`.
- Only final documentation assembly, PDF conversion, and archive packaging (`SB-129`–`SB-131`, `SB-135`) remain for Sprint 4 closure.

---

## 4. Sprint Review & Retrospective

- **Date:** 04/12/2026
- **Location / Platform:** Google Meet
- **Team Members Present:**
  - Phạm Nguyễn Thanh Tùng
  - Trần Quang Minh
  - Phan Ngọc Duy
  - Phạm Lâm Quyền
  - Nguyễn Minh Hoàng
- **Team Members Absent:** None

#### 1. What Went Well
- Successfully delivered **2 end-to-end Functional Groups** (**Feature 5: Layout & Frame Selection** and **Feature 6: Photo Editor**) with Spec Kit artifacts (`006-*`, `007-*`), automated tests, and narrated YouTube demo.
- Addressed all PA3 TA feedback early in Sprint 4, including assigning explicit **Sprint dates (`23 Nov – 5 Dec`)** and **Due Dates** to all 27 Jira work items.
- Audited every architecture diagram (`C4 Level 1–3` and `Deployment Diagram`) directly against the merged `main` source code to ensure zero discrepancies.

#### 2. What Went Wrong
- Parallel development across `Frontend` and `demo` branches introduced minor duplicate/conflicting routes in `router.py`, `photos.py`, and `EventPage.tsx` during integration.
- Initial architecture drafts included planned Sprint 5 services (`Socket.IO`, `Groq AI`) that were not yet present in `main`, requiring a dedicated consistency audit (`SB-118`).

#### 3. What Problems and What Caused the Problems
- Branch divergence occurred because `Frontend` and `demo` evolved separate Studio/Event entry points without an intermediate sync to `main`.
- Draft architecture diagrams copied earlier PA2/PA3 roadmap items (`Socket.IO`, `Groq`) instead of checking `requirements.txt` and `package.json` first.

#### 4. What Can Be Done Differently in the Next Sprint to Improve
- Merge feature branches into `main` more frequently (mid-sprint sync) to minimize integration conflicts.
- Require every architecture/documentation author to verify dependencies against `package.json`, `requirements.txt`, and `router.py` before submitting drafts.

#### 5. What Lessons We Could Learn
- Spec-driven development with Spec Kit plus strict code-to-diagram verification prevents last-minute documentation drift before submission.

---

## 5. Jira Progress Evidence (Sprint 4)

### 5.1. Active Scrum Board (Sprint 4)
![Jira Scrum Board - Sprint 4](./images/jira_board.png)
*Figure 1. SnapBooth Sprint 4 Active Scrum Board showing all 27 work items completed in the Done column.*

### 5.2. Sprint 4 Backlog & Task Assignments
![Jira Backlog - Sprint 4 (Part 1)](./images/jira_log1.png)
*Figure 2. Sprint 4 Backlog (`23 Nov – 5 Dec`, 27 work items) showing assignees, Done status, and explicit due dates.*

![Jira Backlog - Sprint 4 (Part 2)](./images/jira_log2.png)
*Figure 3. Sprint 4 Backlog showing Feature 5 & Feature 6 Spec Kit/implementation tasks, YouTube demo, and PA4-F release tasks.*
