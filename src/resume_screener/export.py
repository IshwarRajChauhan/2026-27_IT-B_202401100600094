"""Results table and CSV export (REQ-5.4)."""

from collections.abc import Sequence

import pandas as pd

from .models import CandidateResult

NOT_EVALUATED = "Not evaluated by the AI model"


def results_frame(results: Sequence[CandidateResult]) -> pd.DataFrame:
    rows = [
        {
            "Rank": r.rank,
            "Candidate": r.candidate_id,
            "File": r.file_name,
            "Final score": r.final_score,
            "Semantic score": r.semantic_score,
            "LLM score": r.evaluation.match_score if r.evaluation else None,
            "Matched skills": ", ".join(r.evaluation.matched_skills) if r.evaluation else "",
            "Missing skills": ", ".join(r.evaluation.missing_skills) if r.evaluation else "",
            "Justification": r.evaluation.justification if r.evaluation else NOT_EVALUATED,
            "Status": str(r.recruiter_status),
        }
        for r in results
    ]
    return pd.DataFrame(rows).astype({"LLM score": "Int64"}) if rows else pd.DataFrame()


def _defuse(value: object) -> object:
    """Stop spreadsheets running a cell that starts like a formula, e.g. a file named `=cmd...`."""
    return "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


def results_csv(results: Sequence[CandidateResult]) -> bytes:
    # The byte order mark lets Excel read non-English characters correctly.
    return results_frame(results).map(_defuse).to_csv(index=False).encode("utf-8-sig")
