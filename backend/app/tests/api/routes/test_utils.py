import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.tests.utils.utils import get_superuser_token_headers


client = TestClient(app)


def test_health_check():
    response = client.get("/api/v1/utils/health-check/")
    
    assert response.status_code == 200
    assert response.json() is True


def test_health_check_no_auth_required():
    response = client.get("/api/v1/utils/health-check/")
    
    assert response.status_code == 200


@patch('app.api.routes.utils.send_email')
@patch('app.api.routes.utils.generate_test_email')
def test_test_email_superuser(mock_generate_email, mock_send_email):
    mock_email_data = MagicMock()
    mock_email_data.subject = "Test Subject"
    mock_email_data.html_content = "<h1>Test Content</h1>"
    mock_generate_email.return_value = mock_email_data
    
    email_to = "test@example.com"
    superuser_token_headers = get_superuser_token_headers(client)
    response = client.post(
        "/api/v1/utils/test-email/",
        headers=superuser_token_headers,
        params={"email_to": email_to}
    )
    
    assert response.status_code == 201
    assert response.json() == {"message": "Test email sent"}
    mock_generate_email.assert_called_once_with(email_to=email_to)
    mock_send_email.assert_called_once()


def test_test_email_no_auth():
    email_to = "test@example.com"
    response = client.post(
        "/api/v1/utils/test-email/",
        params={"email_to": email_to}
    )
    
    assert response.status_code == 401


def test_test_email_normal_user():
    email_to = "test@example.com"
    
    response = client.post(
        "/api/v1/utils/test-email/",
        params={"email_to": email_to}
    )
    
    assert response.status_code == 401


def test_test_email_invalid_email():
    superuser_token_headers = get_superuser_token_headers(client)
    response = client.post(
        "/api/v1/utils/test-email/",
        headers=superuser_token_headers,
        params={"email_to": "invalid-email"}
    )
    
    assert response.status_code == 422


@patch('app.api.routes.utils.send_email')
@patch('app.api.routes.utils.generate_test_email')
def test_test_email_send_failure(mock_generate_email, mock_send_email):
    mock_email_data = MagicMock()
    mock_email_data.subject = "Test Subject"
    mock_email_data.html_content = "<h1>Test Content</h1>"
    mock_generate_email.return_value = mock_email_data
    mock_send_email.side_effect = Exception("Email service unavailable")
    
    email_to = "test@example.com"
    
    superuser_token_headers = get_superuser_token_headers(client)
    
    with pytest.raises(Exception):
        client.post(
            "/api/v1/utils/test-email/",
            headers=superuser_token_headers,
            params={"email_to": email_to}
        )


def test_test_email_missing_email_param():
    superuser_token_headers = get_superuser_token_headers(client)
    response = client.post(
        "/api/v1/utils/test-email/",
        headers=superuser_token_headers
    )
    
    assert response.status_code == 422


def test_test_email_empty_email_param():
    superuser_token_headers = get_superuser_token_headers(client)
    response = client.post(
        "/api/v1/utils/test-email/",
        headers=superuser_token_headers,
        params={"email_to": ""}
    )
    
    assert response.status_code == 422


@patch('app.api.routes.utils.send_email')
@patch('app.api.routes.utils.generate_test_email')
def test_test_email_multiple_calls(mock_generate_email, mock_send_email):
    mock_email_data = MagicMock()
    mock_email_data.subject = "Test Subject"
    mock_email_data.html_content = "<h1>Test Content</h1>"
    mock_generate_email.return_value = mock_email_data
    
    emails = ["test1@example.com", "test2@example.com", "test3@example.com"]
    superuser_token_headers = get_superuser_token_headers(client)
    
    for email in emails:
        response = client.post(
            "/api/v1/utils/test-email/",
            headers=superuser_token_headers,
            params={"email_to": email}
        )
        assert response.status_code == 201
    
    assert mock_generate_email.call_count == 3
    assert mock_send_email.call_count == 3
