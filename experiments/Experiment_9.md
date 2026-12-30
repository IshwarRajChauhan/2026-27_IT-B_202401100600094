# Experiment 9: Software Architecture Design and Design Patterns

Design the architecture of the selected software project using layered, client-server and microservices views, and apply suitable design patterns.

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

To design and document the architecture of the AI-Based Resume Screening and Recruitment System from the layered, client-server and microservices points of view, and to identify the design patterns used in its implementation.

## Objectives

- Describe the layers and the rules between them.
- Describe how the browser, the server and the external services communicate.
- Propose how the system could be divided into microservices.
- Compare the three styles and justify the one chosen.
- Map design patterns to actual classes.

## Architecture 1: Layered

```mermaid
flowchart TD
    subgraph L1["Presentation layer"]
        A["app.py: login, upload, results"]
    end
    subgraph L2["Application layer"]
        direction LR
        B["ScreeningPipeline"] ~~~ C["authenticate()"] ~~~ D["results_csv()"]
    end
    subgraph L3["Domain layer"]
        direction LR
        E["ResumeParser"] ~~~ F["SemanticMatcher"] ~~~ G["Scoring"] ~~~ H["Models"]
    end
    subgraph L4["Infrastructure layer"]
        direction LR
        I["PineconeVectorStore"] ~~~ J["GroqEvaluator"] ~~~ K["SentenceTransformerEmbedder"]
    end
    L1 --> L2 --> L3 --> L4
    L4 --> P["Pinecone, Groq API"]
```

| Layer | Responsibility | Rule |
|---|---|---|
| Presentation | Show screens and collect input | Never calls Pinecone or Groq directly |
| Application | Coordinate a screening, check login, export | Holds no text processing |
| Domain | Parse, match, score and rank | Knows only the interfaces of the services |
| Infrastructure | Talk to models and external APIs | The only layer that uses the vendor SDKs |

The infrastructure classes are kept beside the module they serve, for example `matching/store.py`, so the layers are logical rather than separate folders.

## Architecture 2: Client-Server

```mermaid
flowchart LR
    B["Recruiter's browser"] <-->|"HTTPS and WebSocket"| S["Streamlit server (Python)<br/>screens, pipeline, embedding model"]
    S <-->|HTTPS| P[("Pinecone<br/>vectors only")]
    S <-->|"HTTPS, JSON"| G["Groq API<br/>masked text only"]
```

The browser only displays the page. All processing, API keys and session data stay on the server. Streamlit keeps a WebSocket open so that the server can update the page during a screening. HTTPS for the browser connection is provided by the hosting platform.

| Data | Browser | Server memory | Pinecone | Groq |
|---|---|---|---|---|
| Resume file | Uploads it | Until the session ends | Never | Never |
| Masked text | Never | Until the session ends | Never | During evaluation |
| Vectors | Never | While they are being created | Until the session ends | Never |
| Name, email and phone | In the uploaded file | In the uploaded file | Never, if masked | Never, if masked |

Masking covers emails, phone numbers, links and the name at the top of the resume. Other personal details, such as a postal address, are not detected.

## Architecture 3: Microservices (Conceptual)

Version 1.0 is a single application. If the workload grew, it could be divided as follows.

```mermaid
flowchart LR
    UI["Web client"] --> GW["API gateway and login"]
    GW --> SS["Screening service"]
    SS --> Q{{"Message queue"}}
    Q --> PS["Parsing service"]
    Q --> MS["Matching service"]
    Q --> ES["Evaluation service"]
    MS --> V[("Pinecone")]
    ES --> G["Groq API"]
    SS --> DB[("Sessions and decisions")]
```

| Service | Built from | Reason to separate it |
|---|---|---|
| Parsing | `parsing` | Uses CPU in short bursts and handles untrusted files |
| Matching | `matching` | Needs memory for the embedding model |
| Evaluation | `ranking` | Limited by the Groq rate limit, so it needs a queue |
| Screening | `pipeline` | Owns sessions, decisions and the order of steps |

## Comparison and Decision

| Criterion | Layered, single application | Microservices |
|---|---|---|
| Development effort | Low | High: network calls, deployment and monitoring for each service |
| Deployment | One process | Several services and a queue |
| Scaling | The whole app at once | Each service on its own |
| Failure isolation | One process | Better |
| Fit for a five-member student project | Good | Poor |

**Decision:** a layered application delivered over a client-server connection. The interfaces between modules keep a later division possible.

## Design Patterns

| Pattern | Where it is used | Problem it solves |
|---|---|---|
| Facade | `ScreeningPipeline.run()` | The interface makes one call instead of coordinating five steps |
| Strategy | `VectorStore`, `Embedder` and `Evaluator` with interchangeable classes | Pinecone can be replaced by memory storage for tests or demonstrations |
| Adapter | `PineconeVectorStore`, `GroqEvaluator` | Converts a vendor SDK into the interface the project expects |
| Factory function | `build_pipeline()` | One place decides which classes to create from the settings |
| Dependency injection | `ScreeningPipeline.__init__()` | The pipeline does not create its own services |
| Singleton (by caching) | `get_pipeline()` with `st.cache_resource` | The embedding model is loaded once for all users |

Example of the Strategy pattern:

```python
class VectorStore(Protocol):
    def add(self, namespace, vectors): ...
    def query(self, namespace, vector, count): ...
    def delete(self, namespace): ...

store = InMemoryVectorStore()
if pinecone_key:
    store = PineconeVectorStore(pinecone_key, ...)
matcher = SemanticMatcher(embedder, store)   # works with either
```

## Architecture and Quality Requirements

| Requirement | Architectural decision |
|---|---|
| NFR-2 Query time | Pinecone searches one small namespace. New vectors can take a moment to appear, so the store repeats the query until they do, for at most 30 seconds |
| NFR-3 Evaluation time | Only the top N candidates are sent to the model. See the limitation below |
| NFR-5 LLM failure | The pipeline catches the failure and ranks by semantic score |
| NFR-11 Privacy | Masking happens in the domain layer, before infrastructure is reached |
| NFR-12 Isolation | One namespace per session |
| REQ-6.2 Abandoned sessions | The namespace name contains its date, and old ones are deleted when the app starts |

## Change from the SRS: Language Model

The SRS specifies a Llama-family model on Groq. Groq's deprecation notice says that its Llama 3.1 8B and Llama 3.3 70B models were shut down for free and developer accounts on 16 August 2026. The default is therefore `openai/gpt-oss-20b`, which Groq lists as a replacement and which supports strict JSON schemas. The model name is a setting, so it can be changed without editing code.

**Limitation:** Groq's published limits for this model are 10 requests and 8,000 tokens a minute, and 100 requests a day. At those limits the evaluation of ten candidates is likely to take longer than the 60 seconds in NFR-3, and about ten full screenings a day are possible. Account limits can differ.

## Observation

The layered structure with interfaces gave most of the benefit usually expected from microservices, such as replaceable parts and separate testing, without the cost of running several services.

## Result

The architecture was documented in layered, client-server and microservices views, the layered client-server design was selected with reasons, and six design patterns were mapped to the implementation.

## References

1. Groq, Model Deprecations, https://console.groq.com/docs/deprecations
2. Groq, Structured Outputs, https://console.groq.com/docs/structured-outputs
3. Groq, Rate Limits, https://console.groq.com/docs/rate-limits
