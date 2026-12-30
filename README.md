# AI-Based Resume Screening and Recruitment System

An AI-powered system that helps recruiters screen resumes faster. It parses bulk resumes (PDF/DOCX), converts them into semantic embeddings, stores them in a vector database, matches them against a job description, and uses an LLM to score, rank and justify the best-fit candidates. The recruiter reviews the ranked shortlist and makes the final decision.

## Overview

Recruiters and campus placement cells still shortlist candidates by reading resumes one by one, or by using keyword-based filters that miss candidates who describe the same skill in different words. This project replaces that with a semantic screening workflow:

- The recruiter uploads a batch of resumes and pastes (or uploads) a job description.
- Resumes are parsed, cleaned and PII-masked, then split into chunks and embedded using Hugging Face Sentence Transformers.
- Embeddings are stored in Pinecone and matched against the job description using semantic (cosine) similarity.
- The top candidates are sent to a language model on Groq, which returns a match score, matched and missing skills, and a short evidence-based justification.
- The recruiter reviews the ranked shortlist, marks candidate status, and exports the results as CSV.

The system **recommends**; it never auto-rejects a candidate. The final decision always stays with a human recruiter.

## Core Features

1. **Bulk Resume Upload & Parsing**: Upload many PDF/DOCX resumes at once. Text is extracted, cleaned and PII-masked. Files that cannot be parsed (e.g. scanned images) are flagged without stopping the batch.
2. **Job Description-Based Semantic Matching**: Resume chunks and the job description are embedded and compared in Pinecone, so "built REST APIs with FastAPI" can match "backend API development" even without exact keywords.
3. **AI-Generated Match Score with Reasoning**: A Groq-hosted LLM evaluates the top candidates and returns structured JSON: score (0–100), matched skills, missing skills and a justification grounded in the resume.
4. **Ranked Candidate Shortlist**: Candidates are ranked on a combined score (semantic similarity + LLM score). The recruiter can filter by score and mark each candidate as Shortlisted / On Hold / Rejected.
5. **Exportable Results (CSV)**: The full ranked table, including recruiter decisions, can be downloaded as a CSV file.

## System Architecture

```text
                    Recruiter (Web Browser)
                              |
                              v
                 +-------------------------+
                 |   Streamlit Web App     |
                 |  (upload, JD, results)  |
                 +------------+------------+
                              |
      +-----------------------+------------------------+
      |                       |                        |
      v                       v                        v
+-------------+     +-------------------+     +-------------------+
|  Resume     |     |  Embedding &      |     |  LLM Ranking &    |
|  Parser     |---->|  Matching Module  |---->|  Justification    |
| (PyPDF,     |     | (Sentence-        |     |  Module           |
| python-docx,|     |  Transformers)    |     |  (Groq API)       |
| PII masking)|     +---------+---------+     +---------+---------+
+-------------+               |                         |
                              v                         v
                    +-------------------+     +-------------------+
                    |     Pinecone      |     |  Ranked Shortlist |
                    |  (vector index,   |     |  + CSV Export     |
                    |  per-session      |     +-------------------+
                    |  namespaces)      |
                    +-------------------+
```

- **Frontend:** Streamlit (single web app with upload, job description input, and results views).
- **Parsing:** PyPDF for PDF files, python-docx for DOCX files, followed by text cleaning (ftfy) and PII masking (phonenumbers for phone numbers).
- **Embeddings:** Hugging Face Sentence Transformers (e.g. `all-MiniLM-L6-v2`, 384-dimensional vectors).
- **Vector store:** Pinecone serverless index (cosine metric). Each screening session uses its own namespace so batches never mix.
- **LLM:** `openai/gpt-oss-20b` through the Groq API, with a strict JSON schema. Groq [shut down its Llama 3.1 and 3.3 models](https://console.groq.com/docs/deprecations) for free accounts in August 2026, so the Llama model named in the SRS is no longer the default. Change it with `GROQ_MODEL`.
- **Export:** pandas DataFrame to CSV.
- **Config & secrets:** `.env` locally / `.streamlit/secrets.toml` on deployment (both are git-ignored).

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | Python 3.13 |
| Package / env management | uv |
| Resume parsing | PyPDF, python-docx |
| Embeddings | Hugging Face Sentence Transformers |
| Vector database | Pinecone |
| LLM | Groq API (`openai/gpt-oss-20b`) |
| Data handling & export | pandas (CSV) |
| Login | argon2-cffi (password hashing) |
| Settings | pydantic-settings |
| Testing | pytest, pytest-cov, Streamlit AppTest |
| Version control | Git / GitHub |

## Data Model (high level)

`Recruiter -> ScreeningSession -> JobDescription`
`ScreeningSession -> Resume -> ResumeChunk (vector stored in Pinecone)`
`Resume -> CandidateEvaluation (semantic score, LLM score, matched/missing skills, justification, recruiter status)`

## Team & Roles

| Name | Roll Number | Module | Responsibilities |
|---|---|---|---|
| Ishwar Raj Chauhan (Team Leader) | 202401100600094 | Application Shell & Integration | Repository setup, Streamlit app structure, recruiter login and session management, module integration, release/deployment |
| Kartik Khandelwal | 202401100600099 | Embeddings & Vector Search | Chunking strategy, Sentence Transformer embeddings, Pinecone index and namespaces, job description matching and score aggregation |
| Ramit Gupta | 202401100600139 | Resume Ingestion & Parsing | PDF/DOCX text extraction, text cleaning, PII masking, duplicate detection, parsing report UI |
| Mukul Sharma | 202401100600116 | LLM Ranking & Justification | Groq prompt design, strict JSON output and validation, retries and rate-limit handling, combined scoring |
| Nitin Kumar | 202401100600123 | Results UI, Export & Testing | Results dashboard, candidate status, CSV export, pytest suite, evaluation on a labelled resume set |

## Lab Documentation

The Software Design Principles experiments for this project are in `experiments/`, with the analysis model images in `docs/diagrams/`.

| Experiment | Document | Prepared by |
|---|---|---|
| Experiment 2 | [Problem Identification and Feasibility](experiments/Experiment_2.md) | Ramit Gupta |
| Experiment 3 | [Requirement Gathering and User Stories](experiments/Experiment_3.md) | Nitin Kumar |
| Experiment 4 | [Software Requirements Specification (SRS)](experiments/Experiment_4.md) | Mukul Sharma |
| Experiment 5 | [UML Use Case Modeling](experiments/Experiment_5.md) | Kartik Khandelwal |
| Experiment 6 | [UML Class Diagram Design](experiments/Experiment_6.md) | Kartik Khandelwal |
| Experiment 7 | [UML Sequence and Activity Diagrams](experiments/Experiment_7.md) | Kartik Khandelwal |
| Experiment 8 | [Software Design Principles Report](experiments/Experiment_8.md) | Kartik Khandelwal |
| Experiment 9 | [Software Architecture and Design Patterns](experiments/Experiment_9.md) | Kartik Khandelwal |
| Experiment 11 | [Unit, Integration and White Box Testing](experiments/Experiment_11.md) | Kartik Khandelwal |
| Experiment 13 | [Agile Workflow and Project Management](experiments/Experiment_13.md) | Kartik Khandelwal |
| Repository setup | Project overview and structure | Ishwar Raj Chauhan |

Each experiment is in `experiments/` as Markdown (`.md`, renders on GitHub) and Word (`.docx`, for the lab file).

## Project Structure

```text
2026-27_IT-B_202401100600094/
├── src/resume_screener/
│   ├── app.py               # Streamlit screens
│   ├── pipeline.py          # runs a screening from start to finish
│   ├── parsing/             # extract, clean and mask resumes
│   ├── matching/            # chunking, embeddings, Pinecone, semantic score
│   ├── ranking/             # Groq evaluation, final score, rank order
│   ├── auth.py              # recruiter login
│   ├── config.py            # settings
│   ├── export.py            # results table and CSV
│   └── models.py            # shared data classes
├── test/                    # unit/, integration/ and whitebox/ tests
├── samples/                 # fictional resumes, job description and relevance labels
├── scripts/                 # make_samples.py, evaluate.py
├── experiments/             # lab experiments (.md and .docx)
├── docs/                    # diagrams and test screenshots
├── main.py                  # starts the app
├── pyproject.toml, uv.lock  # dependencies
└── .env.example             # settings template
```

## Getting Started

### 1. Install

You need Git and [uv](https://docs.astral.sh/uv/). uv downloads Python 3.13 if it is missing.

```bash
git clone https://github.com/IshwarRajChauhan/2026-27_IT-B_202401100600094.git
cd 2026-27_IT-B_202401100600094
uv sync
```

The first install is large because the embedding model needs PyTorch.

### 2. Configure

Copy `.env.example` to `.env`. Then create a password hash and paste the printed line into `.env`:

```bash
uv run python -m resume_screener.auth
```

| Setting | Needed? | Without it |
|---|---|---|
| `RECRUITER_USERNAME`, `RECRUITER_PASSWORD_HASH` | Yes | Nobody can log in |
| `PINECONE_API_KEY` | For the full system | Vectors are kept in memory |
| `GROQ_API_KEY` | For AI scores and justifications | Candidates are ranked by semantic similarity only |

The Pinecone index is created automatically. Never commit `.env` or `.streamlit/secrets.toml`; both are in `.gitignore`.

### 3. Run

```bash
uv run main.py
```

Open http://localhost:8501, log in, and try the files in `samples/`. The first start downloads the embedding model, so it needs an internet connection.

### 4. Test

```bash
uv run pytest --cov                  # 84 tests, no keys or internet needed
uv run python scripts/evaluate.py    # ranking quality on the labelled samples
```

`evaluate.py` uses the real embedding model, and also Pinecone and Groq when their keys are set.

## Known Limits

- **Groq limits:** Groq's [published limits](https://console.groq.com/docs/rate-limits) for the default model are 10 requests a minute and 100 a day. Ten candidates can therefore take a few minutes, and about ten full screenings a day are possible.
- **Masking:** emails, phone numbers, links and the name at the top of a resume are masked. Names elsewhere, postal addresses and dates of birth are not.
- **Scanned resumes** cannot be read. They are marked Parse Failed for manual review.
- **Language:** English only.

## Branching Strategy

- `master`: stable, reviewed work only
- `feature/<module>-<short-description>`: one branch per coding task, e.g. `feature/parsing-pii-masking` (PR into `master`)
- `experiment-<n>-<short-name>`: one branch per lab experiment, e.g. `experiment-3-requirements` (PR into `master`)

Each member commits from their own GitHub account. Every PR needs at least one review from another team member before merging.

## Responsible AI

- Email addresses, phone numbers, profile links and the name at the top of a resume are masked before any text is sent to the LLM.
- The LLM is instructed to evaluate only job-relevant evidence and to ignore protected attributes (gender, age, religion, caste, marital status, photo, etc.).
- Every score comes with a justification, so recruiters can see *why* a candidate was ranked.
- The system only recommends. It never rejects a candidate automatically.

## Status

- [x] Repository and uv project setup
- [x] Experiment 2: Problem identification and feasibility
- [x] Experiment 3: Requirement gathering and user stories
- [x] Experiment 4: Software Requirements Specification (SRS)
- [x] Experiments 5, 6, 7, 8, 9, 11 and 13
- [x] Resume parsing and PII masking module
- [x] Embedding and Pinecone matching module
- [x] LLM ranking and justification module
- [x] Streamlit UI and CSV export
- [x] Automated tests (84 tests, 92% coverage)
- [ ] Review of each module by its owner
- [ ] Run with real Pinecone and Groq accounts
- [ ] Ranking evaluation with the real models
- [ ] Deployment
