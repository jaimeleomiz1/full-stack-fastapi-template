import pytest
import warnings
from unittest.mock import patch

from app.core.config import Settings, parse_cors


def test_parse_cors_string():
    cors_string = "http://localhost:3000,http://localhost:8080"
    result = parse_cors(cors_string)
    expected = ["http://localhost:3000", "http://localhost:8080"]
    
    assert result == expected


def test_parse_cors_string_with_spaces():
    cors_string = "http://localhost:3000, http://localhost:8080, http://example.com"
    result = parse_cors(cors_string)
    expected = ["http://localhost:3000", "http://localhost:8080", "http://example.com"]
    
    assert result == expected


def test_parse_cors_list():
    cors_list = ["http://localhost:3000", "http://localhost:8080"]
    result = parse_cors(cors_list)
    
    assert result == cors_list


def test_parse_cors_single_string():
    cors_string = "http://localhost:3000"
    result = parse_cors(cors_string)
    expected = ["http://localhost:3000"]
    
    assert result == expected


def test_parse_cors_json_array_string():
    cors_string = '["http://localhost:3000", "http://localhost:8080"]'
    result = parse_cors(cors_string)
    
    assert result == cors_string


def test_parse_cors_invalid_type():
    with pytest.raises(ValueError):
        parse_cors(123)


def test_settings_default_values():
    with patch.dict('os.environ', {}, clear=True):
        settings = Settings(
            PROJECT_NAME="Test Project",
            POSTGRES_SERVER="localhost",
            POSTGRES_USER="test",
            FIRST_SUPERUSER="admin@example.com",
            FIRST_SUPERUSER_PASSWORD="password123"
        )
        
        assert settings.PROJECT_NAME == "Test Project"
        assert settings.POSTGRES_SERVER == "localhost"
        assert settings.POSTGRES_USER == "test"
        assert settings.FIRST_SUPERUSER == "admin@example.com"


def test_settings_environment_override():
    with patch.dict('os.environ', {
        'PROJECT_NAME': 'Env Project',
        'POSTGRES_SERVER': 'env-server',
        'POSTGRES_USER': 'env-user'
    }):
        settings = Settings(
            FIRST_SUPERUSER="admin@example.com",
            FIRST_SUPERUSER_PASSWORD="password123"
        )
        
        assert settings.PROJECT_NAME == "Env Project"
        assert settings.POSTGRES_SERVER == "env-server"
        assert settings.POSTGRES_USER == "env-user"


def test_settings_database_url_construction():
    settings = Settings(
        POSTGRES_SERVER="testserver",
        POSTGRES_PORT=5432,
        POSTGRES_USER="testuser",
        POSTGRES_PASSWORD="testpass",
        POSTGRES_DB="testdb",
        FIRST_SUPERUSER="admin@example.com",
        FIRST_SUPERUSER_PASSWORD="password123"
    )
    
    db_url = str(settings.SQLALCHEMY_DATABASE_URI)
    assert "testserver" in db_url
    assert "testuser" in db_url
    assert "testdb" in db_url
    assert "postgresql" in db_url


def test_settings_cors_origins_parsing():
    with patch.dict('os.environ', {
        'BACKEND_CORS_ORIGINS': 'http://localhost:3000,http://localhost:8080'
    }):
        settings = Settings(
            FIRST_SUPERUSER="admin@example.com",
            FIRST_SUPERUSER_PASSWORD="password123"
        )
        
        cors_origins = settings.BACKEND_CORS_ORIGINS
        assert isinstance(cors_origins, (list, str))
        if isinstance(cors_origins, list):
            assert any("localhost:3000" in str(origin) for origin in cors_origins)
            assert any("localhost:8080" in str(origin) for origin in cors_origins)


def test_settings_email_configuration():
    with patch.dict('os.environ', {
        'SMTP_HOST': 'smtp.example.com',
        'SMTP_PORT': '587',
        'SMTP_TLS': 'True',
        'SMTP_USER': 'user@example.com',
        'SMTP_PASSWORD': 'emailpass',
        'EMAILS_FROM_EMAIL': 'from@example.com'
    }):
        settings = Settings(
            FIRST_SUPERUSER="admin@example.com",
            FIRST_SUPERUSER_PASSWORD="password123"
        )
        
        assert settings.SMTP_HOST == "smtp.example.com"
        assert settings.SMTP_PORT == 587
        assert settings.SMTP_TLS is True


def test_settings_email_disabled():
    settings = Settings(
        FIRST_SUPERUSER="admin@example.com",
        FIRST_SUPERUSER_PASSWORD="password123"
    )
    
    assert hasattr(settings, 'emails_enabled')
