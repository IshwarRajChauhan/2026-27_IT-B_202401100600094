from io import BytesIO

import pytest
from docx import Document

from resume_screener.models import ParseStatus, UploadedResume
from resume_screener.parsing import ResumeParser
from resume_screener.parsing.clean import clean_text
from resume_screener.parsing.extract import JD_EXTRACTORS, UnsupportedFileError, extract_text
from resume_screener.parsing.mask import find_name, mask_personal_data
from resume_screener.parsing.service import TooManyFilesError

BODY = "Backend developer who builds services in Python and stores records in PostgreSQL."


def docx(*lines, table=None):
    document, buffer = Document(), BytesIO()
    for line in lines:
        document.add_paragraph(line)
    if table:
        grid = document.add_table(rows=0, cols=len(table[0]))
        for row in table:
            for cell, value in zip(grid.add_row().cells, row, strict=True):
                cell.text = value
    document.save(buffer)
    return buffer.getvalue()


def test_docx_text_includes_tables():
    text = extract_text("cv.docx", docx("Skills", table=[["Python", "3 years"]]))
    assert "Skills" in text
    assert "Python | 3 years" in text


def test_txt_is_allowed_only_for_job_descriptions():
    assert extract_text("jd.txt", b"Role", JD_EXTRACTORS) == "Role"
    with pytest.raises(UnsupportedFileError, match="DOCX, PDF"):
        extract_text("cv.txt", b"Role")


def test_clean_text_fixes_bullets_spaces_and_encoding():
    assert clean_text("•  Built\u00a0APIs \n\n\n\n▪ ItÃ¢â‚¬â„¢s   tested") == "- Built APIs\n\n- It's tested"


@pytest.mark.parametrize(
    ("raw", "masked"),
    [
        ("Mail a.b+c@mail.example.co.in now", "Mail [EMAIL] now"),
        ("Call +91 98765 43210 today", "Call [PHONE] today"),
        ("Call 098765-43210 today", "Call [PHONE] today"),
        ("See https://site.example/x and github.com/someone", "See [LINK] and [LINK]"),
        ("Hosted at my-site.vercel.app", "Hosted at [LINK]"),
        (
            "Used Node.js and ASP.NET from 2022 - 2026, CGPA 8.07",
            "Used Node.js and ASP.NET from 2022 - 2026, CGPA 8.07",
        ),
    ],
)
def test_contact_details_are_masked_and_skills_kept(raw, masked):
    assert mask_personal_data("Summary of work\n" + raw).endswith(masked)


@pytest.mark.parametrize(
    ("text", "file_name", "expected"),
    [
        ("Asha Rao\nPython", "", "Asha Rao"),
        ("Name: Asha K. Rao\nPython", "", "Asha K. Rao"),
        ("Curriculum Vitae\nAsha Rao\nasha.rao@example.com", "", "Asha Rao"),
        ("Curriculum Vitae\nAsha Rao\nPython", "asha_rao.pdf", "Asha Rao"),
        ("Curriculum Vitae\nMachine Learning\nPython", "cv.pdf", None),
        ("Software Engineer\nPython", "", None),
        ("Worked on 3 projects\nPython", "", None),
    ],
)
def test_find_name(text, file_name, expected):
    assert find_name(text, file_name) == expected


def test_name_is_masked_everywhere():
    assert (
        mask_personal_data("Asha Rao\nI, ASHA  RAO, declare this is true") == "[NAME]\nI, [NAME], declare this is true"
    )


def test_one_bad_file_does_not_stop_the_batch():
    report = ResumeParser().parse_batch(
        [
            UploadedResume("damaged.pdf", b"%PDF-1.4 not really"),
            UploadedResume("notes.txt", b"text"),
            UploadedResume("empty.docx", docx("")),
            UploadedResume("good.docx", docx("Asha Rao", BODY)),
            UploadedResume("again.docx", docx("Asha Rao", BODY.upper())),
        ]
    )
    failed, duplicate, parsed = ParseStatus.FAILED, ParseStatus.DUPLICATE, ParseStatus.PARSED
    assert [item.status for item in report] == [failed, failed, failed, parsed, duplicate]
    assert all(item.reason for item in report if item.status is not parsed)
    assert report[3].candidate_id == "C004"
    assert "Asha" not in report[3].masked_text


def test_size_limit():
    report = ResumeParser(max_file_mb=1).parse_batch([UploadedResume("big.pdf", b"0" * (1024 * 1024 + 1))])
    assert report[0].reason == "File is larger than 1 MB."


def test_file_count_limit():
    with pytest.raises(TooManyFilesError):
        ResumeParser(max_files=1).parse_batch([UploadedResume("a.pdf", b""), UploadedResume("b.pdf", b"")])
