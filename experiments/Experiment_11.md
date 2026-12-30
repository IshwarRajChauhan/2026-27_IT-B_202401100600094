# Experiment 11: Unit, Integration and White Box Testing

Perform unit testing, integration testing and white box testing on the selected software project and record the expected and actual results.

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

To test the AI-Based Resume Screening and Recruitment System using unit, integration and white box testing, compare expected and actual results, and measure code coverage.

## Objectives

- Test each module on its own.
- Test the modules working together, including the web screens.
- Test every path through one selected function.
- Measure coverage against the SRS target of 70 percent for parsing and matching.

## Test Environment

| Item | Value |
|---|---|
| Language | Python 3.13.18 |
| Tools | pytest 9.2.0, pytest-cov 7.1.0, Streamlit AppTest |
| Test data | Fictional resumes in `samples/`: ten different resumes, one duplicate and one scanned page |
| Command | `uv run pytest --cov` |

**What is simulated:** the tests do not call Pinecone or Groq and do not download the embedding model. A word-count embedder, an in-memory store and simulated server replies stand in for them. The tests therefore prove that the program behaves correctly. They do not measure how good the real models' rankings are.

## Unit Testing

| ID | Module | Input | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| UT1 | `auth` | Correct username and password | Accepted | Accepted | Pass |
| UT2 | `auth` | Correct username, wrong password | Refused | Refused | Pass |
| UT3 | `auth` | Damaged password hash | Refused, no crash | Refused | Pass |
| UT4 | `parsing` | "Call +91 98765 43210 today" | "Call [PHONE] today" | As expected | Pass |
| UT5 | `parsing` | "Used Node.js and ASP.NET from 2022 - 2026, CGPA 8.07" | Text unchanged | Unchanged | Pass |
| UT6 | `parsing` | First line "Software Engineer" | Not treated as a name | Not a name | Pass |
| UT7 | `parsing` | Damaged PDF, TXT file, empty DOCX, valid DOCX, same content again | Failed, Failed, Failed, Parsed, Duplicate | As expected | Pass |
| UT8 | `parsing` | File over the size limit | Parse Failed with the reason | As expected | Pass |
| UT9 | `matching` | 400 words | Chunks of at most 150 words with a 30-word overlap | As expected | Pass |
| UT10 | `matching` | Similarities 0.9, 0.7 and 0.1, best two used | Score 80.0 | 80.0 | Pass |
| UT11 | `matching` | Sessions 6 and 7 days old | Kept, deleted | As expected | Pass |
| UT12 | `ranking` | Semantic 50, LLM 100, weights 0.4 and 0.6 | 80.0 | 80.0 | Pass |
| UT13 | `ranking` | Semantic 50, no LLM score | 50.0 | 50.0 | Pass |
| UT14 | `models` | LLM score of 101 | Rejected | Rejected | Pass |
| UT15 | `export` | File named `=cmd.pdf` | Written as text, not a formula | As expected | Pass |

The table lists representative cases. The unit suite has 49 tests, and all passed.

![Unit test output](../docs/screenshots/exp11_unit_tests.png)

## Integration Testing

| ID | Modules joined | Scenario | Expected result | Actual result | Status |
|---|---|---|---|---|---|
| IT1 | All | Screen the 12 sample files | 10 ranked, 1 duplicate, 1 failed | As expected | Pass |
| IT2 | Parsing and ranking | Read all text sent to the evaluator | No email, phone, link or name from the samples | None found | Pass |
| IT3 | Matching and ranking | Top N set to 5 | The 5 best semantic matches are evaluated | As expected | Pass |
| IT4 | Pipeline and ranking | LLM service is down | 1 call only, semantic ranking and a notice | As expected | Pass |
| IT5 | Pipeline and matching | Vector search fails | Error raised, no vectors left behind | As expected | Pass |
| IT6 | Pipeline and matching | Two sessions, one ended | The other session's data remains | As expected | Pass |
| IT7 | App and auth | Wrong password | Generic message, no upload screen | As expected | Pass |
| IT8 | App and pipeline | Screen 3 files on the web page | Ranking and parsing report shown | As expected | Pass |
| IT9 | App | 31 minutes of inactivity | Logged out | As expected | Pass |

The integration suite has 17 tests, and all passed.

![Integration test output](../docs/screenshots/exp11_integration_tests.png)

## White Box Testing

### Function Selected

`GroqEvaluator.evaluate()` in `src/resume_screener/ranking/evaluator.py` was selected because it has the most important failure paths.

```python
def evaluate(self, candidate_id, masked_resume, job_description):
    try:
        for attempt in Retrying(
            retry=retry_if_exception_type(_InvalidReplyError),
            stop=stop_after_attempt(1 + self.INVALID_REPLY_RETRIES),
        ):
            with attempt:
                return self._ask(candidate_id, masked_resume, job_description)
    except RetryError as error:
        raise EvaluationError("the model did not return a valid evaluation") from error
    except (groq.BadRequestError, groq.UnprocessableEntityError) as error:
        raise EvaluationError("the model refused this request") from error
    except groq.APIError as error:
        raise ServiceUnavailableError("the LLM service is not available") from error
```

The logging line and the final unreachable line are left out here.

### Control Flow

```mermaid
flowchart TD
    A((Start)) --> B[Ask the model]
    B --> C{What happened?}
    C -- Valid reply --> D[Return evaluation]
    C -- Invalid reply --> E{Fewer than 3 attempts?}
    E -- Yes --> B
    E -- No --> F[EvaluationError]
    C -- Request refused --> F
    C -- Service error --> G[ServiceUnavailableError]
    D --> Z(((End)))
    F --> Z
    G --> Z
```

The function has a cyclomatic complexity of 5, measured with `radon`. The five paths below cover it.

| Path | Condition | Expected result | Actual result | Status |
|---|---|---|---|---|
| 1 | Valid reply at the first attempt | Evaluation returned, 1 request | As expected | Pass |
| 2 | Invalid reply, then a valid one | Evaluation returned, 2 requests | As expected | Pass |
| 3 | Three invalid replies | `EvaluationError`, 3 requests | As expected | Pass |
| 4 | HTTP 400, request refused | `EvaluationError` for this candidate only | As expected | Pass |
| 5 | HTTP 401, 429 or 500, or no connection | `ServiceUnavailableError` | As expected | Pass |

Path 2 was tested with text that is not JSON, a score of 400, the wrong candidate identifier and an empty reply. These tests use the real Groq library with simulated server replies. The suite also covers the Pinecone adapter. It has 18 tests, and all passed.

![White box test output](../docs/screenshots/exp11_whitebox_tests.png)

## Code Coverage

| Module | Coverage | SRS target |
|---|---|---|
| `parsing` | 100% | 70% |
| `matching/matcher.py` | 100% | 70% |
| `matching/store.py` | 94% | 70% |
| `matching/embedding.py` | 73% | 70% |
| `ranking` | 94% to 100% | None set |
| `pipeline.py` | 83% | None set |
| `app.py` | 81% | None set |
| **Total** | **92%** | |

The figures include branch coverage. The uncovered lines in `embedding.py` load the real model.

![Coverage report](../docs/screenshots/exp11_coverage.png)

## Checking the Tests

Eight faults were put into the code one at a time, such as removing the email masking, ignoring the username and sending every candidate to the model. The test suite failed for all eight, which shows that it detects these faults.

## Defects Found and Fixed

| Found by | Defect | Fix |
|---|---|---|
| Code review | A second status change in the results table could be lost | The table keeps one fixed copy of its input for each view |
| Browser check | The Status column was hidden beyond the right edge | It was moved next to the file name |

## Not Yet Tested

- Ranking quality with the real embedding model. `scripts/evaluate.py` measures it.
- Screening with real Pinecone and Groq accounts.
- The time limits in NFR-1 to NFR-3.

## Observation

Testing against interfaces made it possible to check failures that are hard to create on purpose, such as a rate limit or a service failure. Simulated tests cannot replace a run with the real services, so that remains a separate task.

## Result

All 84 tests passed: 49 unit, 17 integration and 18 white box tests. Coverage was 92 percent overall, and the parsing and matching modules exceeded the SRS target of 70 percent.
