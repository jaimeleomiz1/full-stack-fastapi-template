import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, timezone

from app.utils import (
    generate_test_email,
    generate_reset_password_email,
    generate_new_account_email,
    generate_password_reset_token,
    verify_password_reset_token,
    send_email,
    render_email_template,
    EmailData
)
from app.core.config import settings


def test_generate_test_email():
    email_to = "test@example.com"
    email_data = generate_test_email(email_to)
    
    assert isinstance(email_data, EmailData)
    assert email_data.subject is not None
    assert email_data.html_content is not None
    assert settings.PROJECT_NAME in email_data.subject
    assert "Test email" in email_data.subject
    assert email_to in email_data.html_content


def test_generate_reset_password_email():
    email_to = "user@example.com"
    email = "user@example.com"
    token = "test_token_123"
    
    email_data = generate_reset_password_email(email_to, email, token)
    
    assert isinstance(email_data, EmailData)
    assert email_data.subject is not None
    assert email_data.html_content is not None
    assert settings.PROJECT_NAME in email_data.subject
    assert "Password recovery" in email_data.subject
    assert email in email_data.subject
    assert token in email_data.html_content
    assert settings.FRONTEND_HOST in email_data.html_content


def test_generate_new_account_email():
    email_to = "newuser@example.com"
    username = "newuser@example.com"
    password = "temppassword123"
    
    email_data = generate_new_account_email(email_to, username, password)
    
    assert isinstance(email_data, EmailData)
    assert email_data.subject is not None
    assert email_data.html_content is not None
    assert settings.PROJECT_NAME in email_data.subject
    assert "New account" in email_data.subject
    assert username in email_data.subject
    assert username in email_data.html_content
    assert password in email_data.html_content
    assert settings.FRONTEND_HOST in email_data.html_content


def test_generate_password_reset_token():
    email = "test@example.com"
    token = generate_password_reset_token(email)
    
    assert token is not None
    assert isinstance(token, str)
    assert len(token) > 0


def test_verify_password_reset_token_valid():
    email = "test@example.com"
    token = generate_password_reset_token(email)
    verified_email = verify_password_reset_token(token)
    
    assert verified_email == email


def test_verify_password_reset_token_invalid():
    invalid_token = "invalid.token.here"
    verified_email = verify_password_reset_token(invalid_token)
    
    assert verified_email is None


def test_verify_password_reset_token_empty():
    verified_email = verify_password_reset_token("")
    assert verified_email is None


def test_verify_password_reset_token_none():
    verified_email = verify_password_reset_token("")
    assert verified_email is None


@patch('app.utils.jwt.decode')
def test_verify_password_reset_token_expired(mock_decode):
    from jwt.exceptions import InvalidTokenError
    mock_decode.side_effect = InvalidTokenError("Token expired")
    
    token = "expired.token.here"
    verified_email = verify_password_reset_token(token)
    
    assert verified_email is None


def test_generate_and_verify_token_roundtrip():
    email = "roundtrip@example.com"
    token = generate_password_reset_token(email)
    verified_email = verify_password_reset_token(token)
    
    assert verified_email == email


@patch('app.utils.settings.emails_enabled', True)
def test_send_email_success():
    with patch('app.utils.emails.send_email') as mock_send:
        mock_send.return_value = None
        
        result = send_email(
            email_to="test@example.com",
            subject="Test Subject",
            html_content="<p>Test content</p>"
        )
        
        mock_send.assert_called_once()
        assert result is None


@patch('app.utils.settings.emails_enabled', False)
def test_send_email_disabled():
    result = send_email(email_to="test@example.com", subject="Test", html_content="Content")
    assert result is None


@patch('app.utils.Path')
@patch('app.utils.Template')
def test_render_email_template(mock_template_class, mock_path):
    mock_path_instance = MagicMock()
    mock_path.return_value.__truediv__.return_value.__truediv__.return_value.__truediv__.return_value = mock_path_instance
    mock_path_instance.read_text.return_value = "Hello {{name}}!"
    
    mock_template = MagicMock()
    mock_template.render.return_value = "Hello John!"
    mock_template_class.return_value = mock_template
    
    result = render_email_template(template_name="test.html", context={"name": "John"})
    
    assert result == "Hello John!"
    mock_template.render.assert_called_once_with({"name": "John"})


def test_email_data_dataclass():
    html_content = "<h1>Test</h1>"
    subject = "Test Subject"
    
    email_data = EmailData(html_content=html_content, subject=subject)
    
    assert email_data.html_content == html_content
    assert email_data.subject == subject
