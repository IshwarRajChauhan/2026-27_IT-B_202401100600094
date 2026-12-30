"""Masking of personal details before storage or evaluation (REQ-2.6, NFR-11).

Covers email addresses, phone numbers, web and profile links, and the candidate's name
where it can be read from the top of the resume. Names in other places, postal addresses
and dates of birth are not detected.
"""

import re
from pathlib import PurePath

import phonenumbers

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_LINK = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|\b(?:[\w-]+\.)*(?:linkedin|github|gitlab|leetcode|hackerrank|codechef|codeforces|kaggle|behance|medium)"
    r"\.com/\S+"
    r"|\b[\w-]+\.(?:github\.io|vercel\.app|netlify\.app)\b\S*",
    re.IGNORECASE,
)
_NAME_LINE = re.compile(r"(?:name\s*[:\-]\s*)?([^\W\d_][^\W\d_.'’-]*(?:[ .'’-]+[^\W\d_]+){1,3})\.?", re.IGNORECASE)

# Words that show a short first line is a heading or job title, not a name.
_NOT_A_NAME = frozenset(
    """resume curriculum vitae cv profile summary objective contact details personal information about
    engineer developer analyst manager intern student designer consultant scientist architect tester lead
    senior junior software data web full stack backend frontend skills education experience projects""".split()
)


def find_name(text: str, file_name: str = "") -> str | None:
    """Return the name printed at the top of the resume, or None when unsure."""
    evidence = " ".join(_EMAIL.findall(text) + _LINK.findall(text) + [PurePath(file_name).stem]).lower()
    for position, line in enumerate([ln.strip() for ln in text.splitlines() if ln.strip()][:4]):
        match = _NAME_LINE.fullmatch(line)
        if not match:
            continue
        words = [word.lower() for word in re.findall(r"[^\W\d_]+", match.group(1))]
        if _NOT_A_NAME.intersection(words):
            continue
        # Below the first line, also require the word in the email, a link or the file name.
        if position == 0 or any(len(word) > 2 and word in evidence for word in words):
            return match.group(1)
    return None


def mask_personal_data(text: str, file_name: str = "", region: str = "IN") -> str:
    name = find_name(text, file_name)
    text = _EMAIL.sub("[EMAIL]", text)
    text = _LINK.sub("[LINK]", text)
    for match in reversed(list(phonenumbers.PhoneNumberMatcher(text, region))):
        text = text[: match.start] + "[PHONE]" + text[match.end :]
    if name:
        pattern = r"\W+".join(re.escape(word) for word in re.findall(r"[^\W\d_]+", name))
        text = re.sub(rf"\b{pattern}\b", "[NAME]", text, flags=re.IGNORECASE)
    return text
