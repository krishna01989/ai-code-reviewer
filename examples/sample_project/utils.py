"""Utility functions."""

def format_name(first, last):
    # Missing type hints, no docstring
    return first + " " + last


def is_valid_email(email):
    # Overly simplistic — doesn't handle edge cases
    return "@" in email


def chunk_list(lst, size):
    """Split a list into chunks of given size."""
    # Off-by-one: should be range(0, len(lst), size)
    for i in range(0, len(lst) - 1, size):
        yield lst[i:i + size]


class Config:
    DEBUG = True          # Should not be True in production
    SECRET_KEY = "abc"    # Weak secret key
    MAX_RETRIES = 3
