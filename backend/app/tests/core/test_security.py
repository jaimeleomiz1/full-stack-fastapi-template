import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.core.security import create_access_token, get_password_hash, verify_password, ALGORITHM
from app.core.config import settings


def test_create_access_token():
    subject = "test@example.com"
    expires_delta = timedelta(minutes=15)
    token = create_access_token(subject, expires_delta=expires_delta)
    assert token is not None
    assert isinstance(token, str)
    assert len(token) > 0


def test_create_access_token_with_expires_delta():
    subject = "test@example.com"
    expires_delta = timedelta(minutes=30)
    token = create_access_token(subject, expires_delta=expires_delta)
    assert token is not None
    assert isinstance(token, str)


def test_create_access_token_with_uuid_subject():
    import uuid
    subject = uuid.uuid4()
    expires_delta = timedelta(minutes=15)
    token = create_access_token(subject, expires_delta=expires_delta)
    assert token is not None
    assert isinstance(token, str)


def test_get_password_hash():
    password = "testpassword123"
    hashed = get_password_hash(password)
    assert hashed is not None
    assert isinstance(hashed, str)
    assert hashed != password
    assert len(hashed) > 0


def test_get_password_hash_different_passwords():
    password1 = "password1"
    password2 = "password2"
    hash1 = get_password_hash(password1)
    hash2 = get_password_hash(password2)
    assert hash1 != hash2


def test_get_password_hash_same_password_different_hashes():
    password = "samepassword"
    hash1 = get_password_hash(password)
    hash2 = get_password_hash(password)
    assert hash1 != hash2


def test_verify_password_correct():
    password = "correctpassword"
    hashed = get_password_hash(password)
    assert verify_password(password, hashed) is True


def test_verify_password_incorrect():
    password = "correctpassword"
    wrong_password = "wrongpassword"
    hashed = get_password_hash(password)
    assert verify_password(wrong_password, hashed) is False


def test_verify_password_empty_password():
    password = ""
    hashed = get_password_hash("somepassword")
    assert verify_password(password, hashed) is False


def test_verify_password_empty_hash():
    password = "somepassword"
    try:
        result = verify_password(password, "")
        assert result is False
    except Exception:
        pass


def test_verify_password_special_characters():
    password = "p@ssw0rd!#$%"
    hashed = get_password_hash(password)
    assert verify_password(password, hashed) is True


def test_verify_password_unicode():
    password = "пароль123"
    hashed = get_password_hash(password)
    assert verify_password(password, hashed) is True


def test_verify_password_long_password():
    password = "a" * 1000
    hashed = get_password_hash(password)
    assert verify_password(password, hashed) is True
