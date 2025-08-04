import pytest
import uuid
from pydantic import ValidationError
from sqlmodel import Session

from app.models import (
    User, UserCreate, UserUpdate, UserUpdateMe, UserRegister, UserPublic,
    Item, ItemCreate, ItemUpdate, ItemPublic,
    Token, TokenPayload, NewPassword, UpdatePassword, Message,
    UsersPublic, ItemsPublic
)


def test_user_create_valid():
    user_data = {
        "email": "test@example.com",
        "password": "validpassword123",
        "full_name": "Test User"
    }
    user = UserCreate(**user_data)
    
    assert user.email == "test@example.com"
    assert user.password == "validpassword123"
    assert user.full_name == "Test User"
    assert user.is_superuser is False


def test_user_create_invalid_email():
    with pytest.raises(ValidationError):
        UserCreate(email="invalid-email", password="password123")


def test_user_create_minimal():
    user = UserCreate(email="minimal@example.com", password="password123456")
    
    assert user.email == "minimal@example.com"
    assert user.password == "password123456"
    assert user.full_name is None


def test_user_create_superuser():
    user = UserCreate(
        email="admin@example.com",
        password="adminpass123",
        is_superuser=True
    )
    
    assert user.is_superuser is True


def test_user_update_partial():
    user_update = UserUpdate(full_name="Updated Name")
    
    assert user_update.full_name == "Updated Name"
    assert user_update.email is None
    assert user_update.password is None


def test_user_update_me_email_change():
    user_update = UserUpdateMe(email="newemail@example.com")
    
    assert user_update.email == "newemail@example.com"
    assert user_update.full_name is None


def test_user_register_valid():
    user_register = UserRegister(
        email="register@example.com",
        password="registerpass123",
        full_name="Register User"
    )
    
    assert user_register.email == "register@example.com"
    assert user_register.password == "registerpass123"
    assert user_register.full_name == "Register User"


def test_user_public_excludes_password():
    user_data = {
        "id": uuid.uuid4(),
        "email": "public@example.com",
        "full_name": "Public User",
        "is_active": True,
        "is_superuser": False
    }
    user_public = UserPublic(**user_data)
    
    assert user_public.email == "public@example.com"
    assert user_public.full_name == "Public User"
    assert not hasattr(user_public, 'password')
    assert not hasattr(user_public, 'hashed_password')


def test_item_create_valid():
    item_data = {
        "title": "Test Item",
        "description": "This is a test item"
    }
    item = ItemCreate(**item_data)
    
    assert item.title == "Test Item"
    assert item.description == "This is a test item"


def test_item_create_minimal():
    item = ItemCreate(title="Minimal Item")
    
    assert item.title == "Minimal Item"
    assert item.description is None


def test_item_create_empty_title():
    with pytest.raises(ValidationError):
        ItemCreate(title="")


def test_item_update_partial():
    item_update = ItemUpdate(description="Updated description")
    
    assert item_update.description == "Updated description"
    assert item_update.title is None


def test_item_public_includes_owner():
    item_data = {
        "id": uuid.uuid4(),
        "title": "Public Item",
        "description": "Public description",
        "owner_id": uuid.uuid4()
    }
    item_public = ItemPublic(**item_data)
    
    assert item_public.title == "Public Item"
    assert item_public.owner_id is not None


def test_token_valid():
    token = Token(access_token="valid.jwt.token", token_type="bearer")
    
    assert token.access_token == "valid.jwt.token"
    assert token.token_type == "bearer"


def test_token_payload_valid():
    payload = TokenPayload(sub="user123")
    
    assert payload.sub == "user123"


def test_new_password_valid():
    new_password = NewPassword(token="reset.token", new_password="newpass123")
    
    assert new_password.token == "reset.token"
    assert new_password.new_password == "newpass123"


def test_update_password_valid():
    update_password = UpdatePassword(
        current_password="oldpass123",
        new_password="newpass123"
    )
    
    assert update_password.current_password == "oldpass123"
    assert update_password.new_password == "newpass123"


def test_message_valid():
    message = Message(message="Operation successful")
    
    assert message.message == "Operation successful"


def test_users_public_valid():
    users_data = [
        UserPublic(
            id=uuid.uuid4(),
            email="user1@example.com",
            is_active=True,
            is_superuser=False
        ),
        UserPublic(
            id=uuid.uuid4(),
            email="user2@example.com",
            is_active=True,
            is_superuser=False
        )
    ]
    users_public = UsersPublic(data=users_data, count=2)
    
    assert len(users_public.data) == 2
    assert users_public.count == 2


def test_items_public_valid():
    items_data = [
        ItemPublic(
            id=uuid.uuid4(),
            title="Item 1",
            owner_id=uuid.uuid4()
        ),
        ItemPublic(
            id=uuid.uuid4(),
            title="Item 2",
            owner_id=uuid.uuid4()
        )
    ]
    items_public = ItemsPublic(data=items_data, count=2)
    
    assert len(items_public.data) == 2
    assert items_public.count == 2


def test_user_email_validation_edge_cases():
    valid_emails = [
        "user@example.com",
        "user.name@example.com",
        "user+tag@example.com",
        "user123@example-domain.com"
    ]
    
    for email in valid_emails:
        user = UserCreate(email=email, password="password123")
        assert user.email == email


def test_user_email_validation_invalid_cases():
    invalid_emails = [
        "invalid-email",
        "@example.com",
        "user@",
        "user..name@example.com",
        "user@.com"
    ]
    
    for email in invalid_emails:
        with pytest.raises(ValidationError):
            UserCreate(email=email, password="password123")


def test_password_field_validation():
    user = UserCreate(email="test@example.com", password="validpassword123")
    assert user.password == "validpassword123"
    
    with pytest.raises(ValidationError):
        UserCreate(email="test@example.com", password="short7")


def test_item_title_validation():
    with pytest.raises(ValidationError):
        ItemCreate(title="")
    
    item = ItemCreate(title="a")
    assert item.title == "a"


def test_model_serialization():
    user = UserCreate(
        email="serialize@example.com",
        password="password123",
        full_name="Serialize User"
    )
    
    user_dict = user.model_dump()
    assert user_dict["email"] == "serialize@example.com"
    assert user_dict["password"] == "password123"
    assert user_dict["full_name"] == "Serialize User"


def test_model_json_serialization():
    item = ItemCreate(title="JSON Item", description="JSON description")
    
    json_str = item.model_dump_json()
    assert "JSON Item" in json_str
    assert "JSON description" in json_str
