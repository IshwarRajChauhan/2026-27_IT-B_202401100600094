"""Turns a batch of uploads into masked text and a parsing report."""

import hashlib
import logging
from collections.abc import Sequence

from ..models import ParsedResume, ParseStatus, UploadedResume
from .clean import clean_text
from .extract import UnsupportedFileError, extract_text
from .mask import mask_personal_data

log = logging.getLogger(__name__)

MIN_TEXT_CHARACTERS = 50


class TooManyFilesError(ValueError):
    """More files were uploaded than one session allows."""


class ResumeParser:
    def __init__(self, max_files: int = 100, max_file_mb: int = 5):
        self._max_files = max_files
        self._max_file_mb = max_file_mb

    def parse_batch(self, uploads: Sequence[UploadedResume]) -> list[ParsedResume]:
        """Parse every file. One bad file never stops the others (REQ-2.4, NFR-4)."""
        if len(uploads) > self._max_files:
            raise TooManyFilesError(f"Upload at most {self._max_files} resumes in one session.")

        report: list[ParsedResume] = []
        first_with_hash: dict[str, str] = {}
        for number, upload in enumerate(uploads, start=1):
            parsed = self._parse_one(f"C{number:03d}", upload, first_with_hash)
            log.info("resume %s: %s", f"C{number:03d}", parsed.status)
            report.append(parsed)
        return report

    def _parse_one(self, candidate_id: str, upload: UploadedResume, seen: dict[str, str]) -> ParsedResume:
        def failed(reason: str) -> ParsedResume:
            return ParsedResume(upload.file_name, ParseStatus.FAILED, reason=reason)

        if len(upload.content) > self._max_file_mb * 1024 * 1024:
            return failed(f"File is larger than {self._max_file_mb} MB.")
        try:
            text = clean_text(extract_text(upload.file_name, upload.content))
        except UnsupportedFileError as error:
            return failed(str(error))
        except Exception as error:  # pypdf and python-docx raise many types on damaged files
            log.warning("resume %s could not be read: %s", candidate_id, type(error).__name__)
            return failed("The file is damaged or password protected.")
        if len(text) < MIN_TEXT_CHARACTERS:
            return failed("No readable text. It may be a scanned image; please review it manually.")

        content_hash = hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest()
        if content_hash in seen:
            return ParsedResume(
                upload.file_name, ParseStatus.DUPLICATE, reason=f"Same content as {seen[content_hash]}."
            )
        seen[content_hash] = upload.file_name
        return ParsedResume(
            upload.file_name, ParseStatus.PARSED, candidate_id, mask_personal_data(text, upload.file_name)
        )
