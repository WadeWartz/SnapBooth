# Weekly Report — Sprint 3

**Course:** CS300 / CSC13002 — Introduction to Software Engineering  
**Project:** SnapBooth  
**Team:** Group 03  
**Sprint:** Sprint 3 (Duration: 09/11/2026 – 21/11/2026)  
**Methodology:** Scrum Framework  

---

## 1. Sprint Planning Meeting

- **Date:** 09/11/2026
- **Location / Platform:** Google Meet
- **Team Members Present:**
  - Phạm Nguyễn Thanh Tùng
  - Trần Quang Minh
  - Phan Ngọc Duy
  - Phạm Lâm Quyền
  - Nguyễn Minh Hoàng
- **Team Members Absent:** None

### 1.1. Sprint Goal
- Revise Project Plan & Vision Document based on self-review / TA feedback (`Changes.md`).
- Complete the Use-Case Model (Mermaid diagrams) and detailed Use-Case Specifications (`UC01`–`UC12`) accompanied by UI Prototypes.
- Implement **1 Functional Group end-to-end (Feature 4: Camera Capture & DB Persistence)** following the Spec Kit workflow.
- Complete foundational Backend (`SB-62`–`SB-64`) and Frontend (`SB-58`–`SB-61`) modules.

### 1.2. Backlog Prioritization & Task Assignment
The team reviewed the Sprint 3 backlog and assigned the following tasks in Jira:

| Task Key | Task Summary | Assignee | Due Date |
|---|---|---|---|
| SB-84 | Sprint Planning | Phạm Nguyễn Thanh Tùng | Nov 2 |
| SB-85 | Scrum Meeting 1 | Phạm Nguyễn Thanh Tùng | Nov 10 |
| SB-58 | [Code][FE] Tạo Landing Page | Trần Quang Minh | Nov 11 |
| SB-59 | [Code][FE] Tạo Log In Page | Trần Quang Minh | Nov 11 |
| SB-60 | [Code][FE] Tạo Register Page | Trần Quang Minh | Nov 11 |
| SB-61 | [Code][FE] Tạo Forgot Password Page | Trần Quang Minh | Nov 11 |
| SB-62 | [Code][BE] Account Authentication | Phạm Nguyễn Thanh Tùng | Nov 10 |
| SB-63 | [Code][BE] Photobooth Session & Event Management | Phạm Nguyễn Thanh Tùng | Nov 15 |
| SB-64 | [Code][BE] Sticker & Asset Management | Phan Ngọc Duy | Nov 15 |
| SB-65 | [Doc] Lập file Changes.md theo dõi thay đổi PA3 | Phạm Nguyễn Thanh Tùng | Nov 15 |
| SB-66 | [Doc] Cập nhật Revised Project Plan (Sprint 3–5) | Phạm Nguyễn Thanh Tùng | Nov 15 |
| SB-67 | [Doc] Cập nhật Detailed Vision Document & NFRs | Phạm Nguyễn Thanh Tùng | Nov 15 |
| SB-68 | [Design] Vẽ sơ đồ Use-Case Diagram tổng thể (Mermaid) | Phan Ngọc Duy | Nov 18 |
| SB-69 | [Doc] Viết đặc tả Use Case nhóm Buồng chụp (UC01 - UC04) | Phạm Lâm Quyền | Nov 15 |
| SB-70 | [Doc] Viết đặc tả Use Case nhóm Host & Live Wall (UC05 - UC08) | Phạm Lâm Quyền | Nov 15 |
| SB-71 | [Doc] Viết đặc tả Use Case nhóm AI & Admin (UC09 - UC12) | Phan Ngọc Duy | Nov 15 |
| SB-74 | [Doc] Chụp và chèn ảnh Prototype vào từng Use Case (`SB-109`, `SB-110`) | Phan Ngọc Duy, Phạm Lâm Quyền | Nov 15 |
| SB-88..95, SB-99 | [UI/UX] Prototype UC01–UC07 & UC11 | Phạm Lâm Quyền | Nov 15 |
| SB-96..98, SB-100 | [UI/UX] Prototype UC08–UC10 & UC12 | Phan Ngọc Duy | Nov 15 |
| SB-79 | [QA] Kiểm thử tích hợp tự động & Xác thực Spec Kit | Nguyễn Minh Hoàng | Nov 20 |
| SB-80 | [Media] Quay video demo Full-Stack có thuyết minh (`SB-101`, `SB-102`) | Nguyễn Minh Hoàng, Trần Quang Minh | Nov 20 |
| SB-86 | Scrum Meeting 2 | Phạm Nguyễn Thanh Tùng | Nov 19 |
| SB-82 | [Doc] Lập báo cáo sử dụng AI | Phạm Nguyễn Thanh Tùng | Nov 20 |
| SB-83 | [Release] Xuất PDF báo cáo | Phạm Nguyễn Thanh Tùng | Nov 20 |
| SB-87 | Sprint Review | Phạm Nguyễn Thanh Tùng | Nov 20 |

---

## 2. Weekly Scrum Meeting 1

- **Date:** 10/11/2026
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
  - `SB-84`: Sprint Planning
  - `SB-62`: [Code][BE] Account Authentication
  - `SB-63`: [Code][BE] Photobooth Session & Event Management
- **To-Do Tasks (What will I do until next week?):**
  - `SB-65`: [Doc] Lập file Changes.md theo dõi thay đổi PA3
  - `SB-66`: [Doc] Cập nhật Revised Project Plan (Sprint 3–5)
  - `SB-67`: [Doc] Cập nhật Detailed Vision Document & NFRs
  - `SB-85`, `SB-86`: Scrum Meeting 1 & Scrum Meeting 2 coordination
  - `SB-82`, `SB-83`, `SB-87`: AI Usage Report, PDF Export, and Sprint Review
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 2. Trần Quang Minh - Frontend Lead
- **Completed Tasks (What have I done since last week?):**
  - `SB-58`: [Code][FE] Tạo Landing Page
  - `SB-59`: [Code][FE] Tạo Log In Page
  - `SB-60`: [Code][FE] Tạo Register Page
  - `SB-61`: [Code][FE] Tạo Forgot Password Page
- **To-Do Tasks (What will I do until next week?):**
  - `SB-102` (Subtask of `SB-80`): Quay video demo Full-Stack có thuyết minh (YouTube)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 3. Phạm Lâm Quyền - Backend Developer
- **Completed Tasks (What have I done since last week?):**
  - `SB-69`: [Doc] Viết đặc tả Use Case nhóm Buồng chụp (UC01 - UC04)
  - `SB-70`: [Doc] Viết đặc tả Use Case nhóm Host & Live Wall (UC05 - UC08)
  - `SB-88`–`SB-95`, `SB-99`: [UI/UX] Prototype UC01–UC07 & UC11 (`Guest Join`, `Camera Studio`, `Photo Review`, `Canvas Editor`, `Final Export`, `Host Auth`, `Event Dashboard`, `Live Wall`, `Asset Library`)
- **To-Do Tasks (What will I do until next week?):**
  - `SB-110` (Subtask of `SB-74`): Viết đặc tả kèm hình ảnh minh họa ở các bước chi tiết
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 4. Phan Ngọc Duy - Backend Lead & AI
- **Completed Tasks (What have I done since last week?):**
  - `SB-64`: [Code][BE] Sticker & Asset Management
  - `SB-71`: [Doc] Viết đặc tả Use Case nhóm AI & Admin (UC09 - UC12)
  - `SB-96`–`SB-98`, `SB-100`: [UI/UX] Prototype UC08–UC10 & UC12 (`Event Album & ZIP`, `AI Concept Advisor`, `Host Moderation`, `System Admin Governance`)
  - `SB-109` (Subtask of `SB-74`): Viết đặc tả kèm hình ảnh minh họa ở các bước chi tiết
- **To-Do Tasks (What will I do until next week?):**
  - `SB-68`: [Design] Vẽ sơ đồ Use-Case Diagram tổng thể (Mermaid)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 5. Nguyễn Minh Hoàng - Full-Stack Developer
- **Completed Tasks (What have I done since last week?):**
  - Supported Frontend & Backend feature reviews (`SB-58`–`SB-61`) and Camera Capture integration preparation
- **To-Do Tasks (What will I do until next week?):**
  - `SB-79`: [QA] Kiểm thử tích hợp tự động & Xác thực Spec Kit
  - `SB-101` (Subtask of `SB-80`): Quay video demo Full-Stack có thuyết minh (YouTube)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

#### Actions (if any):
- Align Use-Case Specifications (`UC01`–`UC12`) and Prototype screenshots into the unified PA3 Markdown report.
- Complete Mermaid Use-Case diagrams (`SB-68`), revised plan/vision (`SB-65`–`SB-67`), QA verification (`SB-79`), and demo video (`SB-80`).

#### Summary of the Meeting:
- Foundational coding tasks (`SB-58`–`SB-64`) and all Use-Case specifications & UI prototypes (`SB-69`–`SB-71`, `SB-88`–`SB-100`) have been marked **Done**.
- Remaining tasks (`SB-65`–`SB-68`, `SB-79`, `SB-80`, `SB-82`, `SB-83`, `SB-110`) were confirmed and assigned across members for Sprint 3 completion.

---

## 3. Weekly Scrum Meeting 2

- **Date:** 19/11/2026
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
  - `SB-65`: [Doc] Lập file Changes.md theo dõi thay đổi PA3
  - `SB-66`: [Doc] Cập nhật Revised Project Plan (Sprint 3–5)
  - `SB-67`: [Doc] Cập nhật Detailed Vision Document & NFRs
  - `SB-85`: Scrum Meeting 1
- **To-Do Tasks (What will I do until next week?):**
  - `SB-86`: Scrum Meeting 2
  - `SB-82`: [Doc] Lập báo cáo sử dụng AI
  - `SB-83`: [Release] Xuất PDF báo cáo
  - `SB-87`: Sprint Review
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 2. Trần Quang Minh - Frontend Lead
- **Completed Tasks (What have I done since last week?):**
  - `SB-102` (Subtask of `SB-80`): Quay video demo Full-Stack có thuyết minh (YouTube)
- **To-Do Tasks (What will I do until next week?):**
  - Review and report back to the Project Manager on the upcoming features to be implemented in the next sprint (Sprint 4)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 3. Phạm Lâm Quyền - Backend Developer
- **Completed Tasks (What have I done since last week?):**
  - `SB-110` (Subtask of `SB-74`): Viết đặc tả kèm hình ảnh minh họa ở các bước chi tiết
- **To-Do Tasks (What will I do until next week?):**
  - Review and report back to the Project Manager on the upcoming features to be implemented in the next sprint (Sprint 4)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 4. Phan Ngọc Duy - Backend Lead & AI
- **Completed Tasks (What have I done since last week?):**
  - `SB-68`: [Design] Vẽ sơ đồ Use-Case Diagram tổng thể (Mermaid)
- **To-Do Tasks (What will I do until next week?):**
  - Review final PA3 documentation and prepare Sprint 4 backend/AI tasks
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

##### 5. Nguyễn Minh Hoàng - Full-Stack Developer
- **Completed Tasks (What have I done since last week?):**
  - `SB-79`: [QA] Kiểm thử tích hợp tự động & Xác thực Spec Kit
  - `SB-101` (Subtask of `SB-80`): Quay video demo Full-Stack có thuyết minh (YouTube)
- **To-Do Tasks (What will I do until next week?):**
  - Review and report back to the Project Manager on the upcoming features to be implemented in the next sprint (Sprint 4)
- **Issues / Obstacles (What issues/problems/obstacles do I have?):**
  - None

#### Actions (if any):
- Trần Quang Minh, Phạm Lâm Quyền, and Nguyễn Minh Hoàng to evaluate and report the target features for Sprint 4 back to the Project Manager.

#### Summary of the Meeting:
- All core PA3 deliverables—including the revised Project Plan & Vision Document (`SB-65`–`SB-67`), Mermaid Use-Case diagrams (`SB-68`), Use-Case specifications with prototype screenshots (`SB-110`), automated integration & Spec Kit verification (`SB-79`), and the narrated full-stack demo video (`SB-80`: `SB-101`, `SB-102`)—were completed on schedule.
- The team finalized remaining release tasks (`SB-82` AI Usage Report, `SB-83` PDF export, `SB-87` Sprint Review) and assigned Trần Quang Minh, Phạm Lâm Quyền, and Nguyễn Minh Hoàng to evaluate and report the target features for Sprint 4 to the Project Manager.

---

## 4. Sprint Review & Retrospective

- **Date:** 20/11/2026
- **Location / Platform:** Google Meet
- **Team Members Present:**
  - Phạm Nguyễn Thanh Tùng
  - Trần Quang Minh
  - Phan Ngọc Duy
  - Phạm Lâm Quyền
  - Nguyễn Minh Hoàng
- **Team Members Absent:** None

#### 1. What Went Well
- Most tasks were done successfully.

#### 2. What Went Wrong
- Some tasks got postponed.

#### 3. What Problems and What Caused the Problems
- Some tasks were postponed due to midterm exams of other courses.

#### 4. What Can Be Done Differently in the Next Sprint to Improve
- Make the schedule more flexible to accommodate academic exam periods.

#### 5. What Lessons We Could Learn
- Plan buffer time around midterm weeks and adjust task deadlines proactively.

---

## 5. Jira Progress Evidence (Sprint 3)

### 5.1. Active Scrum Board (Sprint 3)
![Jira Scrum Board - Sprint 3](./PA3_Doc/jira_board.png)
*Figure 1. Active Scrum Board showing Sprint 3 task distribution across To Do, In Progress, and Done.*

### 5.2. Sprint 3 Backlog & Task Completion
![Jira Backlog - Sprint 3 (Part 1)](./PA3_Doc/jira_backlog_1.png)
*Figure 2. Sprint 3 Backlog showing foundational coding, revised plan/vision, and Use-Case specification tasks.*

![Jira Backlog - Sprint 3 (Part 2)](./PA3_Doc/jira_backlog_2.png)
*Figure 3. Sprint 3 Backlog showing UI prototype tasks, QA verification, demo video, and sprint ceremony items.*
