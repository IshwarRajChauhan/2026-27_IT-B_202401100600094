# Experiment 5: UML Use Case Modeling

Identify the actors and use cases of the selected software project, draw the use case diagram with include, extend and generalization relationships, and write use case descriptions.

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

To identify the actors and functional use cases of the AI-Based Resume Screening and Recruitment System, model them in a UML use case diagram, and describe the main use cases in detail.

## Objectives

- Identify primary and supporting actors.
- Derive use cases from the functional requirements in Experiment 4.
- Model include, extend and generalization relationships.
- Write use case descriptions with main, alternative and exception flows.
- Trace every use case back to the SRS.

## Introduction

A use case model describes what a system does for the people and systems outside it, without describing how it is built. It has four parts:

- **System boundary:** separates what the project builds from what it depends on.
- **Actor:** a role outside the boundary that interacts with the system. A primary actor starts a use case to reach a goal. A supporting actor provides a service.
- **Use case:** a complete piece of behaviour that gives an actor a useful result.
- **Relationships:** `include` is behaviour that always happens as part of another use case. `extend` is behaviour that happens only under a condition. Generalization means one actor or use case is a special kind of another.

## Actors

| Actor | Type | Role in the system |
|---|---|---|
| Recruiter | Primary | Runs screenings, reviews candidates and exports results |
| System Administrator | Primary | Sets API keys, models, score weights and the recruiter login |
| Pinecone | Supporting | Stores resume vectors and returns the closest matches |
| Groq LLM API | Supporting | Evaluates a masked resume against the job description |

The job applicant and the hiring manager are stakeholders but not actors, because neither uses the system directly. "System User" in the diagram is an abstract actor that the recruiter and administrator specialise.

## Use Cases and Traceability

| ID | Use case | Primary actor | SRS requirements |
|---|---|---|---|
| UC1 | Log In | Recruiter | REQ-1.1, REQ-1.2, REQ-1.4 |
| UC2 | Upload Resumes | Recruiter | REQ-2.1, REQ-2.2 |
| UC3 | View Parsing Report | Recruiter | REQ-2.4, REQ-2.7 |
| UC4 | Enter Job Description | Recruiter | REQ-3.1, REQ-3.2 |
| UC5 | Run Screening | Recruiter | REQ-1.3, REQ-3.3 to REQ-3.8 |
| UC6 | View Ranked Shortlist | Recruiter | REQ-5.1, REQ-5.2, REQ-5.5 |
| UC7 | Record Candidate Decision | Recruiter | REQ-5.3 |
| UC8 | Export Results as CSV | Recruiter | REQ-5.4 |
| UC9 | End Session | Recruiter | REQ-6.1, REQ-6.3 |
| UC10 | Configure Models and Weights | Administrator | REQ-6.5 |
| UC11 | Manage API Keys | Administrator | REQ-6.4 |
| UC12 | Parse and Mask Resumes | Included in UC5 | REQ-2.3 to REQ-2.7 |
| UC13 | Match Semantically | Included in UC5 | REQ-3.3 to REQ-3.8 |
| UC14 | Evaluate with LLM | Extends UC5 | REQ-4.1 to REQ-4.7 |
| UC15 | Fall Back to Semantic Ranking | Extends UC5 | NFR-5 |

UC1 to UC11 are the use cases in the SRS. UC12 to UC15 break "Run Screening" into its parts.

## Use Case Diagram

![Use case diagram](../docs/diagrams/exp5_use_case.png)

A solid line joins an actor to a use case. A hollow triangle shows generalization. A dashed arrow points from the base use case to the one it includes, and from the extending use case to the one it extends.

## Use Case Descriptions

### UC1: Log In

| Field | Description |
|---|---|
| Primary actor | Recruiter |
| Precondition | The administrator has set the recruiter username and password hash. |
| Main flow | 1. The recruiter opens the app.<br>2. The system shows the login screen.<br>3. The recruiter enters a username and password.<br>4. The system checks both.<br>5. The screening screen opens. |
| Alternative flow | 4a. Either value is wrong: the system shows "Incorrect username or password." without saying which one. |
| Exception flow | 1a. No login has been set up: the system explains this and does not show the form. |
| Postcondition | The recruiter is logged in until logging out or 30 minutes of inactivity. |

### UC5: Run Screening

| Field | Description |
|---|---|
| Primary actor | Recruiter |
| Supporting actors | Pinecone, Groq LLM API |
| Precondition | The recruiter is logged in, has uploaded at least one resume and has entered a job description. |
| Main flow | 1. The recruiter selects Run screening.<br>2. The system creates a new session.<br>3. It extracts, cleans and masks each resume (UC12).<br>4. It embeds the resumes and scores them against the job description (UC13).<br>5. It sends the top candidates to the LLM (UC14).<br>6. It combines the scores and shows the ranked shortlist. |
| Alternative flows | 3a. A file is damaged, scanned or a duplicate: it is listed in the parsing report and the rest continue.<br>5a. The model gives an invalid reply: the system retries up to two times. |
| Exception flows | 3b. No file can be read: the system shows the report and no ranking.<br>4b. Pinecone cannot be reached: the run stops with a plain message.<br>5b. The LLM service fails: UC15 applies. |
| Postcondition | A ranked shortlist is shown. No candidate status has been changed. |

### UC7: Record Candidate Decision

| Field | Description |
|---|---|
| Primary actor | Recruiter |
| Precondition | A ranked shortlist is on screen. |
| Main flow | 1. The recruiter opens the Status cell of a candidate.<br>2. The recruiter chooses Shortlisted, On Hold or Rejected.<br>3. The system keeps the choice and includes it in the CSV. |
| Alternative flow | 1a. The recruiter first filters by minimum score. Decisions on hidden candidates are kept. |
| Postcondition | The decision belongs to the recruiter. The system never sets it (BR-1, NFR-6). |

### UC9: End Session

| Field | Description |
|---|---|
| Primary actor | Recruiter |
| Supporting actor | Pinecone |
| Precondition | A screening has been run. |
| Main flow | 1. The recruiter selects End session.<br>2. The system deletes the session namespace.<br>3. It clears the results and uploads from the screen. |
| Exception flow | 2a. Deletion fails: the system tells the recruiter. The namespace is deleted at a later start of the app, once it is seven days old. |
| Postcondition | No vectors from the session remain. |

## Observation

Splitting "Run Screening" with include and extend relationships made one design decision visible: parsing and matching always happen, while LLM evaluation is optional. This is why the application can still produce a ranking when no Groq key is set or the service is down.

## Result

Two primary and two supporting actors and fifteen use cases were identified, modelled in a use case diagram and traced to the SRS. Four key use cases were described with their main, alternative and exception flows.
