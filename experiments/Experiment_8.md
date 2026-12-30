# Experiment 8: Software Design Principles Report

Analyse the design of the selected software project using modularization, coupling and cohesion, function-oriented and object-oriented design, and top-down and bottom-up design.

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

To evaluate the design of the AI-Based Resume Screening and Recruitment System using modularization, coupling, cohesion, design approach and design strategy, and to suggest improvements.

## Objectives

- Describe the modules and their responsibilities.
- Measure coupling between modules from the source code.
- Judge the cohesion of each module.
- Compare function-oriented and object-oriented design, and top-down and bottom-up design, for this project.

## Modularization

| Module | Responsibility | Input | Output |
|---|---|---|---|
| `parsing` | Extract, clean and mask resumes | Uploaded files | Masked text and parsing report |
| `matching` | Chunk, embed, store and compare text | Masked text, job description | Semantic score per candidate |
| `ranking` | LLM evaluation, final score and rank | Masked text, job description, semantic score | Evaluations and rank order |
| `pipeline` | Run the steps in order and handle failures | Files and job description | `ScreeningOutcome` |
| `export` | Results table and CSV | Results | CSV file |
| `auth` | Check the recruiter login | Username and password | True or false |
| `config` | Read and check settings | Environment variables | `Settings` |
| `models` | Data shared by the other modules | None | Domain classes |
| `app` | Streamlit screens | User actions | Web page |

```mermaid
flowchart TD
    app --> pipeline
    app --> auth
    app --> export
    app --> parsing
    app --> config
    app --> models
    pipeline --> parsing
    pipeline --> matching
    pipeline --> ranking
    pipeline --> config
    pipeline --> models
    parsing --> models
    matching --> models
    ranking --> models
    export --> models
```

The arrows show imports in the source code. There are no cycles, and `parsing`, `matching` and `ranking` do not depend on each other.

## Coupling

Coupling measures how much modules depend on one another. The table counts the project modules each one imports (outgoing) and the modules that import it (incoming).

| Module | Outgoing | Incoming | Type of coupling | Assessment |
|---|---|---|---|---|
| `models` | 0 | 6 | None outgoing | Shared by many, so it must stay stable |
| `config` | 0 | 2 | None outgoing | Good |
| `auth` | 0 | 1 | None outgoing | Good |
| `parsing` | 1 | 2 | Data | Good |
| `matching` | 1 | 1 | Data | Good |
| `ranking` | 1 | 1 | Data | Good |
| `export` | 1 | 1 | Stamp: it receives whole result objects | Acceptable |
| `pipeline` | 5 | 1 | Control: it decides the order of steps | Expected for a coordinator |
| `app` | 6 | 0 | Data and stamp | Expected for the top layer |

**Risk:** a change to `models` can affect six modules. The classes there hold data and very little logic, which keeps such changes rare.

## Cohesion

| Module | Type of cohesion | Reason |
|---|---|---|
| `auth` | Functional | One task: checking a login |
| `export` | Functional | One task: turning results into a table or file |
| `parsing` | Sequential | Each step uses the output of the one before: extract, clean, mask |
| `matching` | Sequential | Chunk, embed, store, then score |
| `ranking` | Functional | Evaluates and orders candidates |
| `pipeline` | Sequential | Coordinates one workflow |
| `models` | Communicational | Classes that describe the same screening data |
| `config` | Logical | Settings for different features kept together |
| `app` | Procedural | Screens that follow the order of the recruiter's work |

`config` has the weakest cohesion because it groups settings of unrelated features. One file is still easier for an administrator to manage than several, so this was kept.

## Function-Oriented and Object-Oriented Design

| Aspect | Function-oriented | Object-oriented |
|---|---|---|
| Building block | Functions that transform data | Objects with state and behaviour |
| Used in this project for | `clean_text()`, `mask_personal_data()`, `combine_scores()`, `rank_candidates()` | `ScreeningPipeline`, `SemanticMatcher`, `VectorStore`, `GroqEvaluator` |
| Why it fits there | The result depends only on the input, so tests are one line long | They hold a model or a connection, or need to be replaceable |
| Risk | Shared state becomes awkward | Unnecessary classes for simple steps |

The project uses both. Classes are used only where state or replacement is needed.

## Top-Down and Bottom-Up Design

**Top-down:** the SRS divided the system into parsing, matching, ranking and interface before any code existed, and the package structure follows that division.

**Bottom-up:** the smallest parts, such as cleaning and masking, can be built and tested before the pipeline that uses them.

**Approach used:** a combination. Module boundaries came from the SRS, and each module was tested on its own before the integration tests joined them.

## Quality Attributes

| Attribute | Design decision | Evidence |
|---|---|---|
| Reliability | One bad file or one failed evaluation does not stop the batch | `test_one_bad_file_does_not_stop_the_batch`, `test_service_failure_falls_back_to_semantic_ranking` |
| Privacy | Masking happens inside `parsing`, before any other module sees the text | `test_no_contact_details_reach_the_evaluator` |
| Security | Login fails closed when it is not configured | `test_login_is_blocked_until_configured` |
| Maintainability | External services sit behind interfaces | The tests replace them without changing the pipeline |
| Testability | Average cyclomatic complexity of 2.7 per function and method | Measured with `radon` |

## Suggested Improvements

1. Detect names, addresses and dates of birth anywhere in a resume. Only the name at the top is masked now.
2. Evaluate several candidates at once when the Groq plan allows it. Version 1.0 sends one request at a time.
3. Split the settings into one group per module if their number grows.
4. Store recruiter accounts in a database if more than one login is needed.

## Observation

The three processing modules have low coupling and high cohesion because each receives plain data and returns plain data. The dependency on external services is limited to one class each.

## Result

The design was analysed using measured coupling, cohesion types and design approaches. It is modular with no circular dependencies, and four improvements were identified.
