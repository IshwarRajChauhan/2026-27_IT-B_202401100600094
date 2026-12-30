"""Final score and rank order (REQ-4.7, REQ-5.1)."""

from collections.abc import Iterable

from ..models import CandidateResult


def combine_scores(semantic: float, llm: float | None, semantic_weight: float, llm_weight: float) -> float:
    """Weighted average, or the semantic score alone when the model gave none."""
    if llm is None:
        return round(semantic, 1)
    return round((semantic * semantic_weight + llm * llm_weight) / (semantic_weight + llm_weight), 1)


def rank_candidates(results: Iterable[CandidateResult]) -> list[CandidateResult]:
    ordered = sorted(results, key=lambda r: (-r.final_score, -r.semantic_score, r.candidate_id))
    for position, result in enumerate(ordered, start=1):
        result.rank = position
    return ordered
