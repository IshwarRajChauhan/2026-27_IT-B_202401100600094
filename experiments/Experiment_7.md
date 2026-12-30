# Experiment 7: UML Sequence and Activity Diagrams

Model the interactions and the workflow of the selected software project using sequence and activity diagrams.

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

To model how the objects of the AI-Based Resume Screening and Recruitment System interact over time using sequence diagrams, and to model the screening workflow using activity diagrams.

## Objectives

- Show the order of messages for the main use cases.
- Show loops, alternatives and optional steps with combined fragments.
- Model the workflow, including decisions and failure paths.
- Keep both diagram types consistent with the code and with Experiments 5 and 6.

## Introduction

| Diagram | Question it answers | Main elements |
|---|---|---|
| Sequence | Which object sends which message, and when? | Lifelines, messages, `loop`, `alt` and `opt` fragments |
| Activity | What steps and decisions make up the workflow? | Actions, decisions, start and end nodes |

The SRS already contains a high-level sequence diagram. The diagrams here add the real operations and the failure paths.

## Sequence Diagram 1: Log In

```mermaid
sequenceDiagram
    actor R as Recruiter
    participant UI as Streamlit app
    participant S as Settings
    participant A as authenticate()
    R->>UI: Open the app
    UI->>S: Read configuration
    alt Login is not configured
        UI-->>R: Explain that login is not set up
    else Login is configured
        UI-->>R: Show login form
        R->>UI: Username and password
        UI->>A: Entered values and stored Argon2 hash
        A->>A: Check username and password every time
        alt Both correct
            A-->>UI: True
            UI-->>R: Show screening screen
        else Either wrong
            A-->>UI: False
            UI-->>R: Incorrect username or password
        end
    end
```

## Sequence Diagram 2: Run Screening

The short names stand for `ScreeningPipeline`, `ResumeParser`, `SemanticMatcher`, `VectorStore` and `GroqEvaluator`.

```mermaid
sequenceDiagram
    actor R as Recruiter
    participant UI as Streamlit app
    participant P as Pipeline
    participant RP as Parser
    participant M as Matcher
    participant V as Vector store
    participant E as Evaluator
    R->>UI: Run screening
    UI->>P: run()
    P->>RP: parse_batch()
    loop Each file
        RP->>RP: Clean, mask
    end
    RP-->>P: Parsing report
    P->>M: index()
    M->>V: add()
    P->>M: score()
    loop Each JD segment
        M->>V: query()
        V-->>M: Closest chunks
    end
    M-->>P: Semantic scores
    opt Groq key is set
        loop Each of the top N candidates
            P->>E: evaluate()
            loop Up to 3 attempts
                E->>E: Ask, validate
            end
            alt Valid reply
                E-->>P: LLMEvaluation
            else Service failed
                E-->>P: ServiceUnavailable
                Note over P: Stop calling the service.<br/>Remaining candidates keep<br/>their semantic score.
            end
        end
    end
    P->>P: Combine scores and rank
    P-->>UI: ScreeningOutcome
    UI-->>R: Ranked shortlist
```

## Sequence Diagram 3: Review, Export and End Session

```mermaid
sequenceDiagram
    actor R as Recruiter
    participant UI as Streamlit app
    participant X as results_csv()
    participant P as ScreeningPipeline
    participant V as VectorStore
    R->>UI: Set a candidate's status
    UI->>UI: Keep the status with the result
    R->>UI: Download CSV
    UI->>X: All results
    X-->>UI: CSV file
    UI-->>R: screening_results.csv
    R->>UI: End session
    UI->>P: end_session(session)
    P->>V: delete(namespace)
    UI-->>R: Empty screening screen
```

## Activity Diagram 1: Screening Workflow

```mermaid
flowchart TD
    S((Start)) --> L[Enter username and password]
    L --> C{Correct?}
    C -- No --> L
    C -- Yes --> U[Upload resumes and enter job description]
    U --> W{Fewer than 50 words?}
    W -- Yes --> WW[Show warning] --> RUN
    W -- No --> RUN[Run screening]
    RUN --> PA[Parse and mask every file]
    PA --> ANY{Any file readable?}
    ANY -- No --> REP[Show parsing report only] --> U
    ANY -- Yes --> EM[Embed, store and match]
    EM --> KEY{Groq key set?}
    KEY -- No --> RANK
    KEY -- Yes --> LLM[Evaluate top N candidates]
    LLM --> RANK[Combine scores and rank]
    RANK --> SHOW[Show report and ranked shortlist]
    SHOW --> DEC[Recruiter records decisions]
    DEC --> CSV[Download CSV]
    CSV --> END[End session and delete vectors]
    END --> F(((End)))
```

## Activity Diagram 2: Processing One Resume

```mermaid
flowchart TD
    S((Start)) --> A{Larger than 5 MB?}
    A -- Yes --> F[Parse Failed, with the reason]
    A -- No --> B{PDF or DOCX?}
    B -- No --> F
    B -- Yes --> C[Extract text]
    C --> D{Read without error?}
    D -- No --> F
    D -- Yes --> E[Clean spaces, bullets and encoding]
    E --> G{At least 50 characters?}
    G -- No --> F
    G -- Yes --> H{Same content already seen?}
    H -- Yes --> I[Duplicate]
    H -- No --> J[Mask name, email, phone and links]
    J --> K[Parsed, with a candidate ID]
    F --> Z(((End)))
    I --> Z
    K --> Z
```

## Consistency Check

| Diagram element | Use case (Experiment 5) | Class (Experiment 6) |
|---|---|---|
| Sequence 1 | UC1 | `Settings`, `authenticate()` |
| Sequence 2 | UC5, UC12, UC13, UC14, UC15 | `ScreeningPipeline`, `ResumeParser`, `SemanticMatcher`, `GroqEvaluator` |
| Sequence 3 | UC7, UC8, UC9 | `CandidateResult`, `VectorStore` |
| Activity 1 | UC1 to UC9 | All services |
| Activity 2 | UC12 | `ResumeParser`, `ParseStatus` |

## Observation

The sequence diagrams show that the interface reaches Pinecone and Groq only through `ScreeningPipeline`. The activity diagram shows that every failure path for a file ends in a status the recruiter can see, so no resume disappears silently.

## Result

Three sequence diagrams and two activity diagrams were prepared for login, screening, review and resume processing, and were checked against the use cases, the classes and the source code.
