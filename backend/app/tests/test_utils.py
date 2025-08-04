import pytest
from unittest.mock import patch, MagicMock, mock_open
from pathlib import Path

from app.utils import (
    render_email_template,
    send_email,
    generate_test_email,
    generate_reset_password_email,
    generate_new_account_email,
    generate_password_reset_token,
    verify_password_reset_token,
    EmailData,
)


class TestEmailData:
    """Test EmailData dataclass."""
    
    def test_email_data_creation(self):
        """Test EmailData dataclass initialization."""
        email_data = EmailData(
            html_content="<h1>Test</h1>",
            subject="Test Subject"
        )
        assert email_data.html_content == "<h1>Test</h1>"
        assert email_data.subject == "Test Subject"


class TestRenderEmailTemplate:
    """Test email template rendering functionality."""
    
    def test_render_email_template_success(self):
        """Test successful email template rendering."""
        template_content = "<h1>Hello {{ name }}!</h1>"
        context = {"name": "John"}
        
        with patch("pathlib.Path.read_text", return_value=template_content):
            result = render_email_template(
                template_name="test.html",
                context=context
            )
            
        assert result == "<h1>Hello John!</h1>"
    
    def test_render_email_template_with_complex_context(self):
        """Test email template rendering with complex context."""
        template_content = """
        <h1>{{ project_name }}</h1>
        <p>User: {{ username }}</p>
        <p>Valid for: {{ valid_hours }} hours</p>
        """
        context = {
            "project_name": "FastAPI App",
            "username": "test@example.com",
            "valid_hours": 24
        }
        
        with patch("pathlib.Path.read_text", return_value=template_content):
            result = render_email_template(
                template_name="complex.html",
                context=context
            )
            
        assert "FastAPI App" in result
        assert "test@example.com" in result
        assert "24 hours" in result


class TestSendEmail:
    """Test email sending functionality."""
    
    @patch("app.utils.emails.Message")
    @patch("app.utils.settings")
    def test_send_email_with_tls(self, mock_settings, mock_message_class):
        """Test email sending with TLS configuration."""
        mock_settings.emails_enabled = True
        mock_settings.EMAILS_FROM_NAME = "Test App"
        mock_settings.EMAILS_FROM_EMAIL = "test@example.com"
        mock_settings.SMTP_HOST = "smtp.example.com"
        mock_settings.SMTP_PORT = 587
        mock_settings.SMTP_TLS = True
        mock_settings.SMTP_SSL = False
        mock_settings.SMTP_USER = "user@example.com"
        mock_settings.SMTP_PASSWORD = "password123"
        
        mock_message = MagicMock()
        mock_message.send.return_value = "Email sent successfully"
        mock_message_class.return_value = mock_message
        
        send_email(
            email_to="recipient@example.com",
            subject="Test Subject",
            html_content="<h1>Test Content</h1>"
        )
        
        mock_message_class.assert_called_once_with(
            subject="Test Subject",
            html="<h1>Test Content</h1>",
            mail_from=("Test App", "test@example.com")
        )
        
        expected_smtp_options = {
            "host": "smtp.example.com",
            "port": 587,
            "tls": True,
            "user": "user@example.com",
            "password": "password123"
        }
        mock_message.send.assert_called_once_with(
            to="recipient@example.com",
            smtp=expected_smtp_options
        )
    
    @patch("app.utils.emails.Message")
    @patch("app.utils.settings")
    def test_send_email_with_ssl(self, mock_settings, mock_message_class):
        """Test email sending with SSL configuration."""
        mock_settings.emails_enabled = True
        mock_settings.EMAILS_FROM_NAME = "Test App"
        mock_settings.EMAILS_FROM_EMAIL = "test@example.com"
        mock_settings.SMTP_HOST = "smtp.example.com"
        mock_settings.SMTP_PORT = 465
        mock_settings.SMTP_TLS = False
        mock_settings.SMTP_SSL = True
        mock_settings.SMTP_USER = None
        mock_settings.SMTP_PASSWORD = None
        
        mock_message = MagicMock()
        mock_message_class.return_value = mock_message
        
        send_email(
            email_to="recipient@example.com",
            subject="Test Subject",
            html_content="<h1>Test Content</h1>"
        )
        
        expected_smtp_options = {
            "host": "smtp.example.com",
            "port": 465,
            "ssl": True
        }
        mock_message.send.assert_called_once_with(
            to="recipient@example.com",
            smtp=expected_smtp_options
        )
    
    @patch("app.utils.settings")
    def test_send_email_disabled_raises_assertion(self, mock_settings):
        """Test that send_email raises assertion when emails are disabled."""
        mock_settings.emails_enabled = False
        
        with pytest.raises(AssertionError, match="no provided configuration for email variables"):
            send_email(
                email_to="test@example.com",
                subject="Test",
                html_content="<h1>Test</h1>"
            )


class TestEmailGeneration:
    """Test email generation functions."""
    
    @patch("app.utils.render_email_template")
    @patch("app.utils.settings")
    def test_generate_test_email(self, mock_settings, mock_render):
        """Test test email generation."""
        mock_settings.PROJECT_NAME = "FastAPI Test App"
        mock_render.return_value = "<h1>Test Email</h1>"
        
        result = generate_test_email("user@example.com")
        
        assert isinstance(result, EmailData)
        assert result.subject == "FastAPI Test App - Test email"
        assert result.html_content == "<h1>Test Email</h1>"
        
        mock_render.assert_called_once_with(
            template_name="test_email.html",
            context={
                "project_name": "FastAPI Test App",
                "email": "user@example.com"
            }
        )
    
    @patch("app.utils.render_email_template")
    @patch("app.utils.settings")
    def test_generate_reset_password_email(self, mock_settings, mock_render):
        """Test password reset email generation."""
        mock_settings.PROJECT_NAME = "FastAPI Test App"
        mock_settings.FRONTEND_HOST = "https://example.com"
        mock_settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS = 24
        mock_render.return_value = "<h1>Reset Password</h1>"
        
        result = generate_reset_password_email(
            email_to="user@example.com",
            email="user@example.com",
            token="reset_token_123"
        )
        
        assert isinstance(result, EmailData)
        assert result.subject == "FastAPI Test App - Password recovery for user user@example.com"
        assert result.html_content == "<h1>Reset Password</h1>"
        
        expected_context = {
            "project_name": "FastAPI Test App",
            "username": "user@example.com",
            "email": "user@example.com",
            "valid_hours": 24,
            "link": "https://example.com/reset-password?token=reset_token_123"
        }
        mock_render.assert_called_once_with(
            template_name="reset_password.html",
            context=expected_context
        )
    
    @patch("app.utils.render_email_template")
    @patch("app.utils.settings")
    def test_generate_new_account_email(self, mock_settings, mock_render):
        """Test new account email generation."""
        mock_settings.PROJECT_NAME = "FastAPI Test App"
        mock_settings.FRONTEND_HOST = "https://example.com"
        mock_render.return_value = "<h1>Welcome!</h1>"
        
        result = generate_new_account_email(
            email_to="newuser@example.com",
            username="newuser",
            password="temp_password_123"
        )
        
        assert isinstance(result, EmailData)
        assert result.subject == "FastAPI Test App - New account for user newuser"
        assert result.html_content == "<h1>Welcome!</h1>"
        
        expected_context = {
            "project_name": "FastAPI Test App",
            "username": "newuser",
            "password": "temp_password_123",
            "email": "newuser@example.com",
            "link": "https://example.com"
        }
        mock_render.assert_called_once_with(
            template_name="new_account.html",
            context=expected_context
        )


class TestPasswordResetTokens:
    """Test password reset token functionality."""
    
    @patch("app.utils.settings")
    @patch("app.utils.datetime")
    @patch("app.utils.jwt.encode")
    def test_generate_password_reset_token(self, mock_jwt_encode, mock_datetime, mock_settings):
        """Test password reset token generation."""
        from datetime import datetime, timezone, timedelta
        
        mock_settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS = 24
        mock_settings.SECRET_KEY = "test_secret_key"
        
        mock_now = datetime(2023, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        mock_datetime.now.return_value = mock_now
        mock_datetime.timedelta = timedelta
        
        mock_jwt_encode.return_value = "encoded_token_123"
        
        result = generate_password_reset_token("user@example.com")
        
        assert result == "encoded_token_123"
        
        expected_expires = mock_now + timedelta(hours=24)
        expected_payload = {
            "exp": expected_expires.timestamp(),
            "nbf": mock_now,
            "sub": "user@example.com"
        }
        mock_jwt_encode.assert_called_once_with(
            expected_payload,
            "test_secret_key",
            algorithm="HS256"
        )
    
    @patch("app.utils.settings")
    @patch("app.utils.jwt.decode")
    def test_verify_password_reset_token_success(self, mock_jwt_decode, mock_settings):
        """Test successful password reset token verification."""
        mock_settings.SECRET_KEY = "test_secret_key"
        mock_jwt_decode.return_value = {"sub": "user@example.com"}
        
        result = verify_password_reset_token("valid_token_123")
        
        assert result == "user@example.com"
        mock_jwt_decode.assert_called_once_with(
            "valid_token_123",
            "test_secret_key",
            algorithms=["HS256"]
        )
    
    @patch("app.utils.settings")
    @patch("app.utils.jwt.decode")
    def test_verify_password_reset_token_invalid(self, mock_jwt_decode, mock_settings):
        """Test password reset token verification with invalid token."""
        from jwt.exceptions import InvalidTokenError
        
        mock_settings.SECRET_KEY = "test_secret_key"
        mock_jwt_decode.side_effect = InvalidTokenError("Invalid token")
        
        result = verify_password_reset_token("invalid_token")
        
        assert result is None
        mock_jwt_decode.assert_called_once_with(
            "invalid_token",
            "test_secret_key",
            algorithms=["HS256"]
        )
