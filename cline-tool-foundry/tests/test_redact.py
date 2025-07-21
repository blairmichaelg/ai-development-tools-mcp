"""Tests for the redaction utility."""
import pytest
from utils.redact import _redact_dict_recursive

# Sample data for testing
TEST_DATA = {
    "user": "test_user",
    "api_key": "ABC-123",
    "details": {
        "email": "test@example.com",
        "password": "a_secret_password",
        "url": "http://some-insecure-url.com/with/token",
    },
    "history": [
        {"prompt": "What is the secret?"},
        {"response": "The secret is [REDACTED_SECRET]."},
        {"token": "another-secret-token"},
    ],
    "unrelated_field": "This should not be changed.",
}

# Config for redaction
KEYS_TO_REDACT = ["api_key", "password", "token", "secret"]
PATTERNS_TO_REDACT = [
    (r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", "[REDACTED_EMAIL]"),
    (r"https?://\S+", "[REDACTED_URL]"),
]

def test_redact_nested_dict_and_list():
    """
    Tests that redaction correctly traverses nested dictionaries and lists,
    applying both key-based and pattern-based redaction.
    """
    redacted_data = _redact_dict_recursive(
        TEST_DATA, KEYS_TO_REDACT, PATTERNS_TO_REDACT
    )

    # 1. Test key-based redaction
    assert redacted_data["api_key"] == "[REDACTED_API_KEY]"
    assert redacted_data["details"]["password"] == "[REDACTED_PASSWORD]"
    assert redacted_data["history"][2]["token"] == "[REDACTED_TOKEN]"

    # 2. Test pattern-based redaction
    assert redacted_data["details"]["email"] == "[REDACTED_EMAIL]"
    assert redacted_data["details"]["url"] == "[REDACTED_URL]"

    # 3. Test that non-sensitive data is untouched
    assert redacted_data["user"] == "test_user"
    assert redacted_data["unrelated_field"] == "This should not be changed."
    assert redacted_data["history"][0]["prompt"] == "What is the secret?"

def test_redact_no_sensitive_data():
    """Tests that the function does not modify a dictionary with no sensitive data."""
    clean_data = {
        "user": "test_user",
        "message": "This is a clean message.",
        "details": {"info": "Some info here"},
    }
    redacted_data = _redact_dict_recursive(
        clean_data, KEYS_TO_REDACT, PATTERNS_TO_REDACT
    )
    assert redacted_data == clean_data

def test_redact_empty_dict():
    """Tests that the function handles an empty dictionary correctly."""
    redacted_data = _redact_dict_recursive({}, KEYS_TO_REDACT, PATTERNS_TO_REDACT)
    assert redacted_data == {}

def test_redact_string_only():
    """Tests that pattern redaction works on a plain string."""
    text = "Contact me at test@example.com or visit http://example.com."
    redacted_text = _redact_dict_recursive(text, KEYS_TO_REDACT, PATTERNS_TO_REDACT)
    assert redacted_text == "Contact me at [REDACTED_EMAIL] or visit [REDACTED_URL]"

def test_redact_list_of_strings():
    """Tests that redaction works on a list of strings."""
    string_list = [
        "My email is test@example.com.",
        "My password is not here.",
        "My token is also not here.",
    ]
    redacted_list = _redact_dict_recursive(
        string_list, KEYS_TO_REDACT, PATTERNS_TO_REDACT
    )
    assert redacted_list[0] == "My email is [REDACTED_EMAIL]."
    assert redacted_list[1] == "My password is not here."
    assert redacted_list[2] == "My token is also not here."
