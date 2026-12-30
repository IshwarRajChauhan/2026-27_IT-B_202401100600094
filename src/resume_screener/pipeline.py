"""One entry point for a screening run, used by the UI, the tests and the evaluation script."""

import logging
from collections.abc import Callable, Sequence

from .config import Settings
from .matching import (
    Embedder,
    InMemoryVectorStore,
    PineconeVectorStore,
    SemanticMatcher,
    SentenceTransformerEmbedder,
    VectorStore,
)
from .models import (
    CandidateResult,
    LLMEvaluation,
    ParsedResume,
    ParseStatus,
    ScreeningOutcome,
    ScreeningSession,
    UploadedResume,
)
from .parsing import ResumeParser
from .ranking import (
    EvaluationError,
    Evaluator,
    GroqEvaluator,
    ServiceUnavailableError,
    combine_scores,
    rank_candidates,
)

log = logging.getLogger(__name__)

Progress = Callable[[float, str], None]


class ScreeningPipeline:
    def __init__(self, settings: Settings, embedder: Embedder, store: VectorStore, evaluator: Evaluator | None):
        self._settings = settings
        self._parser = ResumeParser(settings.max_files, settings.max_file_mb)
        self._store = store
        self._evaluator = evaluator
        self._matcher = SemanticMatcher(
            embedder, store, settings.chunk_words, settings.chunk_overlap_words, settings.best_chunks
        )

    def run(
        self, uploads: Sequence[UploadedResume], job_description: str, progress: Progress = lambda _done, _text: None
    ) -> ScreeningOutcome:
        session = ScreeningSession()
        progress(0.05, "Reading resumes")
        report = self._parser.parse_batch(uploads)
        parsed = [resume for resume in report if resume.status is ParseStatus.PARSED]
        if not parsed:
            return ScreeningOutcome(session, report, [], ["None of the uploaded files could be read."])

        try:
            progress(0.25, "Comparing resumes with the job description")
            chunk_count = self._matcher.index(session.namespace, parsed)
            semantic = self._matcher.score(session.namespace, job_description, chunk_count)
        except Exception:
            self._discard(session)
            raise

        shortlist = sorted(parsed, key=lambda r: -semantic.get(r.candidate_id, 0.0))[: self._settings.top_n]
        evaluations, notices = self._evaluate(shortlist, job_description, progress)
        results = [self._result(resume, semantic, evaluations) for resume in parsed]
        progress(1.0, "Done")
        log.info("session finished: %d parsed, %d evaluated", len(parsed), len(evaluations))
        return ScreeningOutcome(session, report, rank_candidates(results), notices)

    def end_session(self, session: ScreeningSession) -> None:
        self._store.delete(session.namespace)

    def purge_expired_sessions(self) -> int:
        return self._store.purge_expired(self._settings.namespace_retention_days)

    def _discard(self, session: ScreeningSession) -> None:
        """Remove partly written vectors without hiding the error that stopped the run."""
        try:
            self.end_session(session)
        except Exception:
            log.exception("could not remove a failed session")

    def _evaluate(
        self, shortlist: Sequence[ParsedResume], job_description: str, progress: Progress
    ) -> tuple[dict[str, LLMEvaluation], list[str]]:
        if self._evaluator is None:
            return {}, ["No Groq API key is configured, so candidates are ranked by semantic similarity only."]
        evaluations: dict[str, LLMEvaluation] = {}
        failed = 0
        for position, resume in enumerate(shortlist):
            progress(0.4 + 0.55 * position / len(shortlist), f"AI review {position + 1} of {len(shortlist)}")
            try:
                evaluations[resume.candidate_id] = self._evaluator.evaluate(
                    resume.candidate_id, resume.masked_text, job_description
                )
            except ServiceUnavailableError:
                remaining = len(shortlist) - position + failed
                return evaluations, [
                    f"The AI service stopped responding. {remaining} candidate(s) are ranked by semantic similarity only."
                ]
            except EvaluationError:
                failed += 1
        if failed:
            return evaluations, [f"{failed} candidate(s) got no valid AI review and are ranked by similarity only."]
        return evaluations, []

    def _result(
        self, resume: ParsedResume, semantic: dict[str, float], evaluations: dict[str, LLMEvaluation]
    ) -> CandidateResult:
        semantic_score = semantic.get(resume.candidate_id, 0.0)
        evaluation = evaluations.get(resume.candidate_id)
        final = combine_scores(
            semantic_score,
            evaluation.match_score if evaluation else None,
            self._settings.semantic_weight,
            self._settings.llm_weight,
        )
        return CandidateResult(resume.candidate_id, resume.file_name, semantic_score, final, evaluation)


def build_pipeline(settings: Settings) -> ScreeningPipeline:
    """Choose real services when their keys are present and local fallbacks when not."""
    pinecone_key = settings.pinecone_api_key.get_secret_value()
    groq_key = settings.groq_api_key.get_secret_value()
    store: VectorStore = InMemoryVectorStore()
    if pinecone_key:
        store = PineconeVectorStore(
            pinecone_key,
            settings.pinecone_index_name,
            settings.embedding_dimension,
            settings.pinecone_cloud,
            settings.pinecone_region,
        )
    evaluator = None
    if groq_key:
        evaluator = GroqEvaluator.from_api_key(
            groq_key, settings.groq_model, settings.groq_temperature, settings.llm_resume_word_limit
        )
    return ScreeningPipeline(settings, SentenceTransformerEmbedder(settings.embedding_model), store, evaluator)
