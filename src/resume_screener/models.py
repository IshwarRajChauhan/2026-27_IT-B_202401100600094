"""Domain objects shared by the parsing, matching, ranking and UI modules."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ParseStatus(StrEnum):
    PARSED = "Parsed"
    DUPLICATE = "Duplicate"
    FAILED = "Parse Failed"


class RecruiterStatus(StrEnum):
    NOT_REVIEWED = "Not Reviewed"
    SHORTLISTED = "Shortlisted"
    ON_HOLD = "On Hold"
    REJECTED = "Rejected"


@dataclass(frozen=True)
class UploadedResume:
    file_name: str
    content: bytes


@dataclass(frozen=True)
class ParsedResume:
    file_name: str
    status: ParseStatus
    candidate_id: str = ""
    masked_text: str = field(default="", repr=False)
    reason: str = ""


class LLMReply(BaseModel):
    """Shape requested from the model. Kept free of limits so it is a valid strict JSON schema."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    match_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    justification: str


class LLMEvaluation(LLMReply):
    """The same reply after the limits in REQ-4.2 have been checked."""

    match_score: int = Field(ge=0, le=100)
    justification: str = Field(min_length=1)

    @field_validator("justification")
    @classmethod
    def _at_most_80_words(cls, value: str) -> str:
        if len(value.split()) > 80:
            raise ValueError("justification is longer than 80 words")
        return value


@dataclass
class CandidateResult:
    candidate_id: str
    file_name: str
    semantic_score: float
    final_score: float
    evaluation: LLMEvaluation | None = None
    rank: int = 0
    recruiter_status: RecruiterStatus = RecruiterStatus.NOT_REVIEWED


@dataclass(frozen=True)
class ScreeningSession:
    """One screening run. The namespace carries its date so old ones can be found and purged."""

    session_id: str = field(default_factory=lambda: uuid4().hex)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def namespace(self) -> str:
        return f"session-{self.created_at:%Y%m%d}-{self.session_id}"


@dataclass
class ScreeningOutcome:
    session: ScreeningSession
    parsing_report: list[ParsedResume]
    results: list[CandidateResult]
    notices: list[str] = field(default_factory=list)
