import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.tests.utils.utils import random_email, random_lower_string, get_superuser_token_headers
from app.tests.utils.user import create_random_user


client = TestClient(app)


def test_login_access_token_success(db):
    email = random_email()
    password = random_lower_string()
    user = create_random_user(db)
    
    from app import crud
    from app.models import UserUpdate
    user_update = UserUpdate(email=email, password=password)
    crud.update_user(session=db, db_user=user, user_in=user_update)
    
    login_data = {
        "username": email,
        "password": password,
    }
    
    response = client.post("/api/v1/login/access-token", data=login_data)
    
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"


def test_login_access_token_incorrect_email():
    login_data = {
        "username": "nonexistent@example.com",
        "password": "anypassword",
    }
    
    response = client.post("/api/v1/login/access-token", data=login_data)
    
    assert response.status_code == 400
    assert "Incorrect email or password" in response.json()["detail"]


def test_login_access_token_incorrect_password(db):
    user = create_random_user(db)
    
    login_data = {
        "username": user.email,
        "password": "wrongpassword",
    }
    
    response = client.post("/api/v1/login/access-token", data=login_data)
    
    assert response.status_code == 400
    assert "Incorrect email or password" in response.json()["detail"]


def test_login_access_token_inactive_user(db):
    email = random_email()
    password = random_lower_string()
    user = create_random_user(db)
    
    from app import crud
    from app.models import UserUpdate
    user_update = UserUpdate(email=email, password=password, is_active=False)
    crud.update_user(session=db, db_user=user, user_in=user_update)
    
    login_data = {
        "username": email,
        "password": password,
    }
    
    response = client.post("/api/v1/login/access-token", data=login_data)
    
    assert response.status_code == 400
    assert "Inactive user" in response.json()["detail"]


def test_login_missing_credentials():
    response = client.post("/api/v1/login/access-token", data={})
    
    assert response.status_code == 422


def test_login_empty_credentials():
    login_data = {
        "username": "",
        "password": "",
    }
    
    response = client.post("/api/v1/login/access-token", data=login_data)
    
    assert response.status_code == 400


def test_test_token_valid():
    headers = get_superuser_token_headers(client)
    
    response = client.post("/api/v1/login/test-token", headers=headers)
    
    assert response.status_code == 200
    user_data = response.json()
    assert "email" in user_data
    assert "id" in user_data


def test_test_token_invalid():
    headers = {"Authorization": "Bearer invalid_token"}
    
    response = client.post("/api/v1/login/test-token", headers=headers)
    
    assert response.status_code == 403


def test_test_token_no_auth():
    response = client.post("/api/v1/login/test-token")
    
    assert response.status_code == 401


def test_recover_password_existing_user(db):
    user = create_random_user(db)
    
    response = client.post(f"/api/v1/password-recovery/{user.email}")
    
    assert response.status_code == 200
    assert "Password recovery email sent" in response.json()["message"]


def test_recover_password_nonexistent_user():
    email = "nonexistent@example.com"
    
    response = client.post(f"/api/v1/password-recovery/{email}")
    
    assert response.status_code == 404
    assert "does not exist in the system" in response.json()["detail"]


@patch('app.api.routes.login.send_email')
@patch('app.api.routes.login.generate_reset_password_email')
@patch('app.api.routes.login.generate_password_reset_token')
def test_recover_password_email_sending(mock_token, mock_email, mock_send, db):
    user = create_random_user(db)
    mock_token.return_value = "test_token"
    mock_email_data = MagicMock()
    mock_email_data.subject = "Password Reset"
    mock_email_data.html_content = "<h1>Reset Password</h1>"
    mock_email.return_value = mock_email_data
    
    response = client.post(f"/api/v1/password-recovery/{user.email}")
    
    assert response.status_code == 200
    mock_token.assert_called_once_with(email=user.email)
    mock_email.assert_called_once()
    mock_send.assert_called_once()


def test_reset_password_valid_token(db):
    user = create_random_user(db)
    
    from app.utils import generate_password_reset_token
    token = generate_password_reset_token(user.email)
    new_password = random_lower_string()
    
    reset_data = {
        "token": token,
        "new_password": new_password
    }
    
    response = client.post("/api/v1/reset-password/", json=reset_data)
    
    assert response.status_code == 200
    assert "Password updated successfully" in response.json()["message"]


def test_reset_password_invalid_token():
    new_password = random_lower_string()
    
    reset_data = {
        "token": "invalid_token",
        "new_password": new_password
    }
    
    response = client.post("/api/v1/reset-password/", json=reset_data)
    
    assert response.status_code == 400
    assert "Invalid token" in response.json()["detail"]


def test_reset_password_nonexistent_user():
    from app.utils import generate_password_reset_token
    token = generate_password_reset_token("nonexistent@example.com")
    new_password = random_lower_string()
    
    reset_data = {
        "token": token,
        "new_password": new_password
    }
    
    response = client.post("/api/v1/reset-password/", json=reset_data)
    
    assert response.status_code == 404
    assert "does not exist in the system" in response.json()["detail"]


def test_reset_password_inactive_user(db):
    user = create_random_user(db)
    
    from app import crud
    from app.models import UserUpdate
    user_update = UserUpdate(is_active=False)
    crud.update_user(session=db, db_user=user, user_in=user_update)
    
    from app.utils import generate_password_reset_token
    token = generate_password_reset_token(user.email)
    new_password = random_lower_string()
    
    reset_data = {
        "token": token,
        "new_password": new_password
    }
    
    response = client.post("/api/v1/reset-password/", json=reset_data)
    
    assert response.status_code == 400
    assert "Inactive user" in response.json()["detail"]


def test_recover_password_html_content(db):
    user = create_random_user(db)
    headers = get_superuser_token_headers(client)
    
    response = client.post(
        f"/api/v1/password-recovery-html-content/{user.email}",
        headers=headers
    )
    
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_recover_password_html_content_nonexistent_user():
    headers = get_superuser_token_headers(client)
    
    response = client.post(
        "/api/v1/password-recovery-html-content/nonexistent@example.com",
        headers=headers
    )
    
    assert response.status_code == 404
    assert "does not exist in the system" in response.json()["detail"]


def test_recover_password_html_content_no_auth(db):
    user = create_random_user(db)
    
    response = client.post(f"/api/v1/password-recovery-html-content/{user.email}")
    
    assert response.status_code == 401


def test_recover_password_html_content_normal_user(db):
    user = create_random_user(db)
    
    response = client.post(f"/api/v1/password-recovery-html-content/{user.email}")
    
    assert response.status_code == 401
