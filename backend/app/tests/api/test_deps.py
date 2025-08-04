import pytest
from unittest.mock import patch, MagicMock
from fastapi import HTTPException
from sqlmodel import Session

from app.api.deps import get_current_user, get_current_active_superuser, get_db
from app.models import User
from app.core.config import settings


def test_get_db():
    db_generator = get_db()
    db_session = next(db_generator)
    
    assert isinstance(db_session, Session)
    
    try:
        next(db_generator)
    except StopIteration:
        pass


@patch('app.api.deps.jwt.decode')
@patch('app.api.deps.Session')
def test_get_current_user_valid_token(mock_session_class, mock_jwt_decode):
    mock_session = MagicMock()
    mock_session_class.return_value.__enter__.return_value = mock_session
    
    mock_jwt_decode.return_value = {"sub": "123"}
    
    mock_user = User(id=123, email="test@example.com", is_active=True)
    mock_session.get.return_value = mock_user
    
    result = get_current_user(mock_session, "valid_token")
    
    assert result == mock_user
    mock_jwt_decode.assert_called_once_with(
        "valid_token", settings.SECRET_KEY, algorithms=["HS256"]
    )


@patch('app.api.deps.jwt.decode')
def test_get_current_user_invalid_token(mock_jwt_decode):
    from jwt.exceptions import InvalidTokenError
    mock_jwt_decode.side_effect = InvalidTokenError("Invalid token")
    
    mock_session = MagicMock()
    
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(mock_session, "invalid_token")
    
    assert exc_info.value.status_code == 403
    assert "Could not validate credentials" in str(exc_info.value.detail)


@patch('app.api.deps.jwt.decode')
def test_get_current_user_validation_error(mock_jwt_decode):
    from pydantic import ValidationError
    mock_jwt_decode.side_effect = ValidationError([], User)
    
    mock_session = MagicMock()
    
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(mock_session, "token_with_invalid_payload")
    
    assert exc_info.value.status_code == 403
    assert "Could not validate credentials" in str(exc_info.value.detail)


@patch('app.api.deps.jwt.decode')
def test_get_current_user_user_not_found(mock_jwt_decode):
    mock_jwt_decode.return_value = {"sub": "999"}
    
    mock_session = MagicMock()
    mock_session.get.return_value = None
    
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(mock_session, "valid_token")
    
    assert exc_info.value.status_code == 404
    assert "User not found" in str(exc_info.value.detail)


@patch('app.api.deps.jwt.decode')
def test_get_current_user_inactive_user(mock_jwt_decode):
    mock_jwt_decode.return_value = {"sub": "123"}
    
    mock_user = User(id=123, email="test@example.com", is_active=False)
    mock_session = MagicMock()
    mock_session.get.return_value = mock_user
    
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(mock_session, "valid_token")
    
    assert exc_info.value.status_code == 400
    assert "Inactive user" in str(exc_info.value.detail)


def test_get_current_active_superuser_valid():
    mock_user = User(id=1, email="admin@example.com", is_superuser=True, is_active=True)
    
    result = get_current_active_superuser(mock_user)
    
    assert result == mock_user


def test_get_current_active_superuser_not_superuser():
    mock_user = User(id=1, email="user@example.com", is_superuser=False, is_active=True)
    
    with pytest.raises(HTTPException) as exc_info:
        get_current_active_superuser(mock_user)
    
    assert exc_info.value.status_code == 403
    assert "doesn't have enough privileges" in str(exc_info.value.detail)


def test_get_current_active_superuser_none_user():
    mock_user = User(id=1, email="user@example.com", is_superuser=None, is_active=True)
    
    with pytest.raises(HTTPException) as exc_info:
        get_current_active_superuser(mock_user)
    
    assert exc_info.value.status_code == 403
