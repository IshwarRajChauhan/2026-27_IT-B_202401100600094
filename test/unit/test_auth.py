import pytest
from argon2 import PasswordHasher

from resume_screener.auth import authenticate

HASH = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash("Correct#Horse1")


@pytest.mark.parametrize(
    ("username", "password", "expected"),
    [
        ("recruiter", "Correct#Horse1", True),
        ("  recruiter ", "Correct#Horse1", True),
        ("recruiter", "wrong", False),
        ("someone", "Correct#Horse1", False),
        ("Recruiter", "Correct#Horse1", False),
        ("", "", False),
    ],
)
def test_login_result(username, password, expected):
    assert authenticate(username, password, "recruiter", HASH) is expected


def test_damaged_hash_is_a_failed_login():
    assert authenticate("recruiter", "Correct#Horse1", "recruiter", "not-a-hash") is False
