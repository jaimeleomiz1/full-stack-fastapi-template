import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import settings
from app.models import User
from app.tests.utils.utils import random_email, random_lower_string


def test_create_user(client: TestClient, db: Session) -> None:
    r = client.post(
        f"{settings.API_V1_STR}/private/users/",
        json={
            "email": "pollo@listo.com",
            "password": "password123",
            "full_name": "Pollo Listo",
        },
    )

    assert r.status_code == 200

    data = r.json()

    user = db.exec(select(User).where(User.id == data["id"])).first()

    assert user
    assert user.email == "pollo@listo.com"
    assert user.full_name == "Pollo Listo"


def test_create_user_private_enhanced(client: TestClient, db: Session) -> None:
    email = random_email()
    password = random_lower_string()
    full_name = "Private User Enhanced"
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": full_name,
        "is_verified": True
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["email"] == email
    assert created_user["full_name"] == full_name
    assert "password" not in created_user
    assert "hashed_password" not in created_user


def test_create_user_private_minimal(client: TestClient, db: Session) -> None:
    email = random_email()
    password = random_lower_string()
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": "Minimal User"
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["email"] == email
    assert created_user["full_name"] == "Minimal User"


def test_create_user_private_invalid_email(client: TestClient, db: Session) -> None:
    user_data = {
        "email": "invalid-email",
        "password": "password123",
        "full_name": "Invalid Email User"
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 422


def test_create_user_private_missing_fields(client: TestClient, db: Session) -> None:
    user_data = {
        "email": random_email()
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 422


def test_create_user_private_empty_password(client: TestClient, db: Session) -> None:
    user_data = {
        "email": random_email(),
        "password": "",
        "full_name": "Empty Password User"
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 422


def test_create_user_private_long_email(client: TestClient, db: Session) -> None:
    long_email = "a" * 100 + "@example.com"
    
    user_data = {
        "email": long_email,
        "password": "password123",
        "full_name": "Long Email User"
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["email"] == long_email


def test_create_user_private_special_characters(client: TestClient, db: Session) -> None:
    email = random_email()
    password = "p@ssw0rd!#$%"
    full_name = "Special Chars User"
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": full_name
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["email"] == email
    assert created_user["full_name"] == full_name


def test_create_user_private_unicode_name(client: TestClient, db: Session) -> None:
    email = random_email()
    password = random_lower_string()
    full_name = "Пользователь Тест"
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": full_name
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["full_name"] == full_name


def test_create_user_private_is_verified_false(client: TestClient, db: Session) -> None:
    email = random_email()
    password = random_lower_string()
    
    user_data = {
        "email": email,
        "password": password,
        "full_name": "Unverified User",
        "is_verified": False
    }
    
    response = client.post(f"{settings.API_V1_STR}/private/users/", json=user_data)
    
    assert response.status_code == 200
    created_user = response.json()
    assert created_user["email"] == email
