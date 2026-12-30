"""Recruiter login. Run `python -m resume_screener.auth` to create a password hash."""

import hmac
from getpass import getpass

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

LOGIN_ERROR = "Incorrect username or password."

_hasher = PasswordHasher()


def authenticate(username: str, password: str, expected_username: str, password_hash: str) -> bool:
    """Check both fields every time, so neither the result nor the timing says which was wrong."""
    username_ok = hmac.compare_digest(username.strip().encode(), expected_username.encode())
    try:
        password_ok = _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        password_ok = False
    return username_ok and password_ok


if __name__ == "__main__":
    print("RECRUITER_PASSWORD_HASH='" + _hasher.hash(getpass("Password for the recruiter login: ")) + "'")
