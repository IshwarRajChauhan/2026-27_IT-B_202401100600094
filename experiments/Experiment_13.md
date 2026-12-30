# Experiment 13: Agile Workflow and Project Management

Demonstrate Agile project management for the selected software project using user stories, a product backlog, sprint planning, task allocation and a Scrum board.

**Course:** Software Design Principles (SDP)  
**Project Title:** AI-Based Resume Screening and Recruitment System  
**Class / Section:** IT-B (2026-27)  
**Prepared by:** Kartik Khandelwal (202401100600099), for the project team  
**Repository:** `https://github.com/IshwarRajChauhan/2026-27_IT-B_202401100600094`

### Team Members

| Name | Roll Number | Module |
|---|---|---|
| Ishwar Raj Chauhan (Team Leader) | 202401100600094 | Application Shell & Integration |
| Kartik Khandelwal | 202401100600099 | Embeddings & Vector Search |
| Ramit Gupta | 202401100600139 | Resume Ingestion & Parsing |
| Mukul Sharma | 202401100600116 | LLM Ranking & Justification |
| Nitin Kumar | 202401100600123 | Results UI, Export & Testing |

---

## Aim

To plan and track the AI-Based Resume Screening and Recruitment System using Agile practices: user stories, a prioritised product backlog, two sprint plans, task allocation and a Scrum board.

## Objectives

- Convert the user stories from Experiment 3 into a product backlog.
- Prioritise and estimate the backlog.
- Plan two sprints and allocate tasks.
- Track progress honestly on a Scrum board.
- Review the current state and plan the next steps.

## Basis of This Report

The board shows the state of the repository on 31 December 2026. The sprints below are plans. Their dates, estimates and task owners are proposals until the team agrees on them. No past meetings are claimed.

## Proposed Scrum Roles

| Member | Role | Module |
|---|---|---|
| Ishwar Raj Chauhan | Product Owner and developer | Application Shell & Integration |
| Kartik Khandelwal | Scrum Master and developer | Embeddings & Vector Search |
| Ramit Gupta | Developer | Resume Ingestion & Parsing |
| Mukul Sharma | Developer | LLM Ranking & Justification |
| Nitin Kumar | Developer and tester | Results UI, Export & Testing |

## Product Backlog

Points are relative estimates, not hours.

| ID | User story (Experiment 3) | Priority | Points | Sprint |
|---|---|---|---|---|
| PB1 | US1: Log in securely | High | 3 | 1 |
| PB2 | US2, US3: Upload many resumes and see unreadable ones flagged | High | 5 | 1 |
| PB3 | US10: Hide personal details from the AI | High | 5 | 1 |
| PB4 | US4, US5: Enter a job description and rank candidates by relevance | High | 8 | 1 |
| PB5 | US6, US7: See matched skills, missing skills and a justification | High | 8 | 1 |
| PB6 | US8, US9: Record decisions and export a CSV | Medium | 5 | 1 |
| PB7 | Confirm that rankings are good with the real models | High | 5 | 2 |
| PB8 | Make the app available online | Medium | 5 | 2 |
| PB9 | Write a short recruiter guide (SRS section 2.6) | Low | 2 | 2 |

## Definition of Done

A code task is Done when its acceptance criteria are met, all tests pass and another team member has reviewed it. A document is Done after the member responsible for it has checked it.

## Sprint Plans

| Sprint | Goal | Length | Backlog items | Points |
|---|---|---|---|---|
| 1 | A working screening from login to CSV | 2 weeks | PB1 to PB6 | 34 |
| 2 | Checked with real services, deployed and documented | 1 week | PB7 to PB9 | 12 |

## Task Allocation

| Task | Sprint | Backlog item | Description | Owner | State |
|---|---|---|---|---|---|
| T1 | 1 | PB1 | Login, session timeout and logout | Ishwar | Testing |
| T2 | 1 | PB2 | PDF and DOCX extraction, parsing report | Ramit | Testing |
| T3 | 1 | PB3 | Masking of contact details and name | Ramit | Testing |
| T4 | 1 | PB4 | Chunking, embeddings, Pinecone store and scoring | Kartik | Testing |
| T5 | 1 | PB5 | Groq evaluation, validation and fallback | Mukul | Testing |
| T6 | 1 | PB6 | Results table, status and CSV | Nitin | Testing |
| T7 | 1 | PB1 to PB6 | Automated test suites | Nitin | Testing |
| T8 | 2 | PB7 | Run one screening with real Pinecone and Groq keys | Kartik, Mukul | To Do |
| T9 | 2 | PB7 | Run `scripts/evaluate.py` and decide the score weights (TBD-2) | Kartik | To Do |
| T10 | 2 | PB8 | Deploy the app and store the secrets | Ishwar | To Do |
| T11 | 2 | PB9 | Recruiter guide | Nitin | To Do |

The code for T1 to T7 is written and its automated tests pass. These tasks are in Testing, not Done, because the owner of each module still has to review it.

## Scrum Board

| To Do | In Progress | Testing (awaiting owner review) | Done |
|---|---|---|---|
| **T8** Real service run<br>Kartik, Mukul | No tasks | **T1** Login<br>Ishwar | No tasks |
| **T9** Evaluate ranking<br>Kartik | | **T2** Parsing<br>Ramit | |
| **T10** Deployment<br>Ishwar | | **T3** Masking<br>Ramit | |
| **T11** Recruiter guide<br>Nitin | | **T4** Matching<br>Kartik | |
| | | **T5** LLM evaluation<br>Mukul | |
| | | **T6** Results and CSV<br>Nitin | |
| | | **T7** Test suites<br>Nitin | |

## Progress Review

| Measure | Value |
|---|---|
| Tasks | 11: 4 To Do, 0 In Progress, 7 Testing, 0 Done |
| Automated tests | 84 passed, 0 failed |
| Code coverage | 92% |
| Velocity | Not measured, because no sprint has been closed |

### Risks

| Risk | Effect | Response |
|---|---|---|
| Groq's free limits (100 requests a day) | About ten full screenings a day | Lower the top N value during demonstrations |
| Real model quality is unknown | Weights may be wrong | T9 before the final presentation |
| Members do not know each other's modules | Difficult viva questions | Each owner reviews and explains their module to the team |

### Next Steps

1. Each owner reviews their module and moves it to Done.
2. The team agrees on sprint dates and owners.
3. Complete T8 and T9 before deployment.

## Observation

Keeping "tests pass" separate from "Done" gives a more accurate picture of progress. The code is complete enough to demonstrate, but it has not been reviewed by the team or used with the real services.

## Result

A backlog of nine items, two sprint plans, eleven allocated tasks and a Scrum board were prepared. Seven tasks are in Testing and four are in To Do, with the next steps identified.
