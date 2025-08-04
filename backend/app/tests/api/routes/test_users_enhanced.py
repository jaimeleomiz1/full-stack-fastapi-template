import pytest
import uuid
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.tests.utils.utils import random_email, random_lower_string, get_superuser_token_headers
from app.tests.utils.user import create_random_user, user_authentication_headers


client = TestClient(app)


def test_read_users_superuser():
    headers = get_superuser_token_headers(client)
    
    response = client.get("/api/v1/users/", headers=headers)
    
    assert response.status_code == 200
    users_data = response.json()
    assert "data" in users_data
    assert "count" in users_data
    assert isinstance(users_data["data"], list)
    assert isinstance(users_data["count"], int)


def test_read_users_normal_user(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    response = client.get("/api/v1/users/", headers=headers)
    
    assert response.status_code == 403


def test_read_users_no_auth():
    response = client.get("/api/v1/users/")
    
    assert response.status_code == 401


def test_read_users_pagination():
    headers = get_superuser_token_headers(client)
    
    response = client.get("/api/v1/users/?skip=0&limit=5", headers=headers)
    
    assert response.status_code == 200
    users_data = response.json()
    assert len(users_data["data"]) <= 5


@patch('app.api.routes.users.send_email')
@patch('app.api.routes.users.generate_new_account_email')
def test_create_user_superuser(mock_email, mock_send):
    headers = get_superuser_token_headers(client)
    email = random_email()
    password = random_lower_string()
    
    mock_email_data = MagicMock()
    mock_email_data.subject = "New Account"
    mock_email_data.html_content = "<h1>Welcome</h1>"
    mock_email.return_value = mock_email_data
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": "Test User"
    }
    
    response = client.post("/api/v1/users/", json=user_data, headers=headers)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["email"] == email
    assert created_user["full_name"] == "Test User"


def test_create_user_duplicate_email():
    headers = get_superuser_token_headers(client)
    email = random_email()
    password = random_lower_string()
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": "First User"
    }
    
    response1 = client.post("/api/v1/users/", json=user_data, headers=headers)
    assert response1.status_code == 200
    
    user_data["full_name"] = "Second User"
    response2 = client.post("/api/v1/users/", json=user_data, headers=headers)
    
    assert response2.status_code == 400
    assert "already exists" in response2.json()["detail"]


def test_create_user_normal_user(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    user_data = {
        "email": random_email(),
        "password": random_lower_string(),
        "full_name": "Test User"
    }
    
    response = client.post("/api/v1/users/", json=user_data, headers=headers)
    
    assert response.status_code == 403


def test_update_user_me(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    new_full_name = "Updated Name"
    update_data = {
        "full_name": new_full_name
    }
    
    response = client.patch("/api/v1/users/me", json=update_data, headers=headers)
    
    assert response.status_code == 200
    updated_user = response.json()
    assert updated_user["full_name"] == new_full_name


def test_update_user_me_email_conflict(db):
    password = "testpassword"
    user1 = create_random_user(db, password=password)
    user2 = create_random_user(db, password=password)
    
    headers = user_authentication_headers(
        client=client, email=user1.email, password=password
    )
    
    update_data = {
        "email": user2.email
    }
    
    response = client.patch("/api/v1/users/me", json=update_data, headers=headers)
    
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_update_user_me_no_auth():
    update_data = {
        "full_name": "Updated Name"
    }
    
    response = client.patch("/api/v1/users/me", json=update_data)
    
    assert response.status_code == 401


def test_update_password_me(db):
    current_password = "testpassword"
    user = create_random_user(db, password=current_password)
    new_password = "newpassword123"
    
    headers = user_authentication_headers(
        client=client, email=user.email, password=current_password
    )
    
    password_data = {
        "current_password": current_password,
        "new_password": new_password
    }
    
    response = client.patch("/api/v1/users/me/password", json=password_data, headers=headers)
    
    assert response.status_code == 200
    assert "Password updated successfully" in response.json()["message"]


def test_update_password_me_incorrect_current():
    headers = get_superuser_token_headers(client)
    
    password_data = {
        "current_password": "wrongpassword",
        "new_password": "newpassword123"
    }
    
    response = client.patch("/api/v1/users/me/password", json=password_data, headers=headers)
    
    assert response.status_code == 400
    assert "Incorrect password" in response.json()["detail"]


def test_update_password_me_same_password():
    headers = get_superuser_token_headers(client)
    
    password_data = {
        "current_password": "changethis",
        "new_password": "changethis"
    }
    
    response = client.patch("/api/v1/users/me/password", json=password_data, headers=headers)
    
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert "password" in detail.lower() or "same" in detail.lower()


def test_read_user_me(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    response = client.get("/api/v1/users/me", headers=headers)
    
    assert response.status_code == 200
    user_data = response.json()
    assert user_data["email"] == user.email


def test_delete_user_me(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    response = client.delete("/api/v1/users/me", headers=headers)
    
    assert response.status_code == 200
    assert "User deleted successfully" in response.json()["message"]


def test_delete_user_me_superuser():
    headers = get_superuser_token_headers(client)
    
    response = client.delete("/api/v1/users/me", headers=headers)
    
    assert response.status_code == 403
    assert "not allowed to delete themselves" in response.json()["detail"]


def test_register_user():
    email = random_email()
    password = random_lower_string()
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": "Registered User"
    }
    
    response = client.post("/api/v1/users/signup", json=user_data)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["email"] == email
    assert created_user["full_name"] == "Registered User"


def test_register_user_duplicate_email():
    email = random_email()
    password = random_lower_string()
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": "First User"
    }
    
    response1 = client.post("/api/v1/users/signup", json=user_data)
    assert response1.status_code == 200
    
    user_data["full_name"] = "Second User"
    response2 = client.post("/api/v1/users/signup", json=user_data)
    
    assert response2.status_code == 400
    assert "already exists" in response2.json()["detail"]


def test_read_user_by_id_self(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    response = client.get(f"/api/v1/users/{user.id}", headers=headers)
    
    assert response.status_code == 200
    user_data = response.json()
    assert user_data["id"] == str(user.id)


def test_read_user_by_id_superuser(db):
    user = create_random_user(db)
    headers = get_superuser_token_headers(client)
    
    response = client.get(f"/api/v1/users/{user.id}", headers=headers)
    
    assert response.status_code == 200
    user_data = response.json()
    assert user_data["id"] == str(user.id)


def test_read_user_by_id_normal_user_other(db):
    password = "testpassword"
    user1 = create_random_user(db, password=password)
    user2 = create_random_user(db, password=password)
    
    headers = user_authentication_headers(
        client=client, email=user1.email, password=password
    )
    
    response = client.get(f"/api/v1/users/{user2.id}", headers=headers)
    
    assert response.status_code == 403


def test_update_user_superuser(db):
    user = create_random_user(db)
    headers = get_superuser_token_headers(client)
    
    new_full_name = "Updated by Admin"
    update_data = {
        "full_name": new_full_name
    }
    
    response = client.patch(f"/api/v1/users/{user.id}", json=update_data, headers=headers)
    
    assert response.status_code == 200
    updated_user = response.json()
    assert updated_user["full_name"] == new_full_name


def test_update_user_not_found():
    headers = get_superuser_token_headers(client)
    fake_id = uuid.uuid4()
    
    update_data = {
        "full_name": "Updated Name"
    }
    
    response = client.patch(f"/api/v1/users/{fake_id}", json=update_data, headers=headers)
    
    assert response.status_code == 404
    assert "does not exist" in response.json()["detail"]


def test_delete_user_superuser(db):
    user = create_random_user(db)
    headers = get_superuser_token_headers(client)
    
    response = client.delete(f"/api/v1/users/{user.id}", headers=headers)
    
    assert response.status_code == 200
    assert "User deleted successfully" in response.json()["message"]


def test_delete_user_self_as_superuser():
    headers = get_superuser_token_headers(client)
    
    me_response = client.get("/api/v1/users/me", headers=headers)
    user_id = me_response.json()["id"]
    
    response = client.delete(f"/api/v1/users/{user_id}", headers=headers)
    
    assert response.status_code == 403
    assert "not allowed to delete themselves" in response.json()["detail"]


def test_delete_user_not_found():
    headers = get_superuser_token_headers(client)
    fake_id = uuid.uuid4()
    
    response = client.delete(f"/api/v1/users/{fake_id}", headers=headers)
    
    assert response.status_code == 404
    assert "User not found" in response.json()["detail"]
