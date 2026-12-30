# Experiment 6: UML Class Diagram Design

Identify the classes, attributes, operations and relationships of the selected software project and draw its class diagram.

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

To identify the classes of the AI-Based Resume Screening and Recruitment System with their attributes, operations and relationships, and to model them in UML class diagrams.

## Objectives

- Identify classes from the requirements and the entity relationship diagram in Experiment 4.
- Assign responsibilities using CRC cards.
- Model realization, composition, aggregation, association and dependency.
- Apply the SOLID principles.
- Keep the diagrams consistent with the source code in `src/resume_screener/`.

## Introduction

A class diagram shows the static structure of an object-oriented system. The relationships used here are:

| Relationship | Meaning | Example in this project |
|---|---|---|
| Realization | A class fulfils an interface | `PineconeVectorStore` realizes `VectorStore` |
| Generalization | A class is a special kind of another | `LLMEvaluation` specialises `LLMReply` |
| Composition | The part does not outlive the whole | `ScreeningOutcome` owns its `CandidateResult` objects |
| Aggregation | The part can exist without the whole | `ScreeningPipeline` is given a `VectorStore` |
| Dependency | One class uses another briefly | `ResumeParser` reads an `UploadedResume` |

## Identifying Classes

Nouns in the requirements suggest classes and verbs suggest operations.

| Requirement text | Class | Operation |
|---|---|---|
| "accept PDF and DOCX files", "detect duplicate uploads" | `ResumeParser` | `parse_batch()` |
| "generate normalised embeddings" | `Embedder` | `embed()` |
| "store chunk vectors in the session namespace" | `VectorStore` | `add()`, `query()`, `delete()` |
| "compute a semantic score for each candidate" | `SemanticMatcher` | `index()`, `score()` |
| "request a JSON response containing match score" | `GroqEvaluator`, `LLMEvaluation` | `evaluate()` |
| "generate a unique session identifier" | `ScreeningSession` | `namespace` |
| "set each candidate status" | `CandidateResult`, `RecruiterStatus` | attribute change |

### CRC Cards

| Class | Responsibilities | Collaborators |
|---|---|---|
| `ScreeningPipeline` | Run the steps of a screening in order; fall back when the LLM fails; end sessions | `ResumeParser`, `SemanticMatcher`, `VectorStore`, `Evaluator` |
| `ResumeParser` | Check, extract, clean and mask each file; report its status | `UploadedResume`, `ParsedResume` |
| `SemanticMatcher` | Split text into chunks; index them; score candidates | `Embedder`, `VectorStore` |
| `VectorStore` | Keep each session's vectors separate; find the closest; delete them | `ChunkVector`, `ChunkMatch` |
| `GroqEvaluator` | Ask the model for an evaluation; check it; retry invalid replies | `LLMReply`, `LLMEvaluation` |
| `CandidateResult` | Hold one candidate's scores, rank and recruiter status | `LLMEvaluation`, `RecruiterStatus` |

## Class Diagram 1: Domain Model

```mermaid
classDiagram
    class ScreeningOutcome {
        +session: ScreeningSession
        +parsing_report: list
        +results: list
        +notices: list
    }
    class ScreeningSession {
        +session_id: str
        +created_at: datetime
        +namespace() str
    }
    class UploadedResume {
        +file_name: str
        +content: bytes
    }
    class ParsedResume {
        +file_name: str
        +status: ParseStatus
        +candidate_id: str
        +masked_text: str
        +reason: str
    }
    class CandidateResult {
        +candidate_id: str
        +file_name: str
        +semantic_score: float
        +final_score: float
        +rank: int
        +evaluation: LLMEvaluation
        +recruiter_status: RecruiterStatus
    }
    class LLMReply {
        +candidate_id: str
        +match_score: int
        +matched_skills: list
        +missing_skills: list
        +justification: str
    }
    class LLMEvaluation {
        -_at_most_80_words(value) str
    }
    class ParseStatus {
        <<enumeration>>
        PARSED
        DUPLICATE
        FAILED
    }
    class RecruiterStatus {
        <<enumeration>>
        NOT_REVIEWED
        SHORTLISTED
        ON_HOLD
        REJECTED
    }
    ScreeningOutcome "1" *-- "1" ScreeningSession
    ScreeningOutcome "1" *-- "0..*" ParsedResume
    ScreeningOutcome "1" *-- "0..*" CandidateResult
    CandidateResult "1" *-- "0..1" LLMEvaluation
    LLMReply <|-- LLMEvaluation
    ParsedResume --> ParseStatus
    CandidateResult --> RecruiterStatus
    ParsedResume ..> UploadedResume : created from
```

## Class Diagram 2: Services

```mermaid
classDiagram
    class ScreeningPipeline {
        -_settings: Settings
        -_parser: ResumeParser
        -_matcher: SemanticMatcher
        -_store: VectorStore
        -_evaluator: Evaluator
        +run(uploads, jd) ScreeningOutcome
        +end_session(session)
        +purge_expired_sessions() int
    }
    class ResumeParser {
        -_max_files: int
        -_max_file_mb: int
        +parse_batch(uploads) list
        -_parse_one(upload) ParsedResume
    }
    class SemanticMatcher {
        -_best_chunks: int
        +split(text) list
        +index(namespace, resumes) int
        +score(namespace, jd, count) dict
    }
    class Embedder {
        <<interface>>
        +embed(texts) ndarray
    }
    class VectorStore {
        <<interface>>
        +add(namespace, vectors)
        +query(namespace, vector, count) list
        +delete(namespace)
        +purge_expired(days) int
    }
    class Evaluator {
        <<interface>>
        +evaluate(id, resume, jd) LLMEvaluation
    }
    class SentenceTransformerEmbedder
    class PineconeVectorStore
    class InMemoryVectorStore
    class GroqEvaluator {
        +INVALID_REPLY_RETRIES: int
        +from_api_key(...) GroqEvaluator
        -_ask(id, resume, jd) LLMEvaluation
    }
    ScreeningPipeline *-- ResumeParser
    ScreeningPipeline *-- SemanticMatcher
    ScreeningPipeline o-- VectorStore
    ScreeningPipeline o-- "0..1" Evaluator
    SemanticMatcher o-- Embedder
    SemanticMatcher o-- VectorStore
    Embedder <|.. SentenceTransformerEmbedder
    VectorStore <|.. PineconeVectorStore
    VectorStore <|.. InMemoryVectorStore
    Evaluator <|.. GroqEvaluator
```

Some parameter lists are shortened to keep the diagram readable, and `jd` stands for job description. In Python these interfaces are written as `typing.Protocol` classes. A class realizes one by having the same methods, without naming it as a parent.

## Design Principles Applied

| Principle | How the design follows it |
|---|---|
| Single Responsibility | Extraction, cleaning, masking, matching, evaluation and export are in separate modules |
| Open/Closed | A new vector database needs a new `VectorStore` class and one line in `build_pipeline()`; the matcher does not change |
| Liskov Substitution | The tests run the same pipeline with `InMemoryVectorStore` in place of `PineconeVectorStore` |
| Interface Segregation | `Embedder` and `Evaluator` have one method each |
| Dependency Inversion | `ScreeningPipeline` receives its store and evaluator instead of creating them |

## Differences from the ER Diagram

The ER diagram in Experiment 4 is a conceptual model. The code differs in three places:

- **Recruiter** is not a class. Version 1.0 has one recruiter login, read from configuration.
- **Job description** is passed as text, because each session uses exactly one.
- **Resume chunk** text is not stored. Only its vector, candidate identifier and chunk number are kept, as SRS section 6 requires.

## Observation

Separating the domain classes from the services keeps the data simple and the external dependencies replaceable. Because the pipeline depends on interfaces, the complete workflow can be tested without a network connection.

## Result

The classes, attributes, operations and relationships of the system were identified and modelled in two class diagrams that match the source code, and the SOLID principles were mapped to specific design decisions.
