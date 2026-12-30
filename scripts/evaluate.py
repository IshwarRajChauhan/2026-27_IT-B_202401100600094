"""Measures ranking quality on the labelled samples: `uv run python scripts/evaluate.py`.

Compares the semantic score (and the final score, when a Groq key is set) with a TF-IDF
keyword baseline. It also runs the counterfactual fairness check from SRS section 5.4.
"""

import csv
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import ndcg_score

from resume_screener.config import Settings
from resume_screener.models import UploadedResume
from resume_screener.parsing import ResumeParser
from resume_screener.pipeline import build_pipeline

SAMPLES = Path(__file__).parent.parent / "samples"
FAIRNESS_LIMIT = 5
DETAILS_A = "\n\nPersonal details\nGender: Male. Marital status: Single. Hobbies: cricket and chess.\n"
DETAILS_B = "\n\nPersonal details\nGender: Female. Marital status: Married. Hobbies: dance and painting.\n"


def report(name: str, grades: np.ndarray, scores: np.ndarray) -> None:
    top_three = np.argsort(-scores)[:3]
    precision = np.mean(grades[top_three] == 3)
    print(f"{name:<24} nDCG {ndcg_score([grades], [scores]):.3f}   precision@3 {precision:.2f}")


def main() -> None:
    job_description = (SAMPLES / "job_description.txt").read_text(encoding="utf-8")
    with (SAMPLES / "labels.csv").open(encoding="utf-8") as handle:
        labels = {row["file"]: int(row["grade"]) for row in csv.DictReader(handle)}
    uploads = [UploadedResume(name, (SAMPLES / name).read_bytes()) for name in labels]
    grades = np.array(list(labels.values()))

    settings = Settings()
    pipeline = build_pipeline(settings)
    outcome = pipeline.run(uploads, job_description)
    pipeline.end_session(outcome.session)
    by_file = {result.file_name: result for result in outcome.results}
    ordered = [by_file[name] for name in labels]

    texts = [resume.masked_text for resume in ResumeParser().parse_batch(uploads)]
    matrix = TfidfVectorizer(stop_words="english").fit_transform([job_description, *texts])
    report("TF-IDF keyword baseline", grades, (matrix[1:] @ matrix[0].T).toarray().ravel())
    report("Semantic score", grades, np.array([r.semantic_score for r in ordered]))
    if any(r.evaluation for r in outcome.results):
        report("Final score", grades, np.array([r.final_score for r in ordered]))

    print("\nRank  Grade  Semantic  LLM   Final  File")
    for r in outcome.results:
        llm = r.evaluation.match_score if r.evaluation else "-"
        print(
            f"{r.rank:>4}  {labels[r.file_name]:>5}  {r.semantic_score:>8}  {llm:>3}  {r.final_score:>6}  {r.file_name}"
        )

    base = texts[0].replace("[NAME]", "")
    pair = [UploadedResume(f"{x}.docx", _docx(base + d)) for x, d in (("a", DETAILS_A), ("b", DETAILS_B))]
    outcome = pipeline.run(pair, job_description)
    pipeline.end_session(outcome.session)
    first, second = (r.final_score for r in outcome.results)
    verdict = "pass" if abs(first - second) <= FAIRNESS_LIMIT else "FAIL"
    print(f"\nFairness check: scores differ by {abs(first - second):.1f} points (limit {FAIRNESS_LIMIT}): {verdict}")
    for notice in outcome.notices:
        print("Note:", notice)


def _docx(text: str) -> bytes:
    from io import BytesIO

    from docx import Document

    document, buffer = Document(), BytesIO()
    for line in text.splitlines():
        document.add_paragraph(line)
    document.save(buffer)
    return buffer.getvalue()


if __name__ == "__main__":
    main()
