import pytest
from sqlmodel import Session
from unittest.mock import patch

from app import crud
from app.models import User, UserCreate, UserUpdate
from app.tests.utils.utils import random_email, random_lower_string
from app.tests.utils.user import create_random_user


def test_create_user_with_hashed_password(db: Session):
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    
    user = crud.create_user(session=db, user_create=user_in)
    
    assert user.email == email
    assert hasattr(user, "hashed_password")
    assert user.hashed_password != password
    assert user.is_active is True


def test_get_user_by_email_not_found(db: Session):
    email = "nonexistent@example.com"
    user = crud.get_user_by_email(session=db, email=email)
    
    assert user is None


def test_get_user_by_email_case_sensitivity(db: Session):
    email = random_email().lower()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    
    created_user = crud.create_user(session=db, user_create=user_in)
    
    found_user = crud.get_user_by_email(session=db, email=email.upper())
    assert found_user is None
    
    found_user = crud.get_user_by_email(session=db, email=email)
    assert found_user is not None
    assert found_user.email == email


def test_authenticate_user_success(db: Session):
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    
    created_user = crud.create_user(session=db, user_create=user_in)
    
    authenticated_user = crud.authenticate(session=db, email=email, password=password)
    
    assert authenticated_user is not None
    assert authenticated_user.email == email
    assert authenticated_user.id == created_user.id


def test_authenticate_user_wrong_password(db: Session):
    email = random_email()
    password = random_lower_string()
    wrong_password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    
    crud.create_user(session=db, user_create=user_in)
    
    authenticated_user = crud.authenticate(session=db, email=email, password=wrong_password)
    
    assert authenticated_user is None


def test_authenticate_user_not_found(db: Session):
    email = "nonexistent@example.com"
    password = random_lower_string()
    
    authenticated_user = crud.authenticate(session=db, email=email, password=password)
    
    assert authenticated_user is None


def test_authenticate_inactive_user(db: Session):
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, is_active=False)
    
    created_user = crud.create_user(session=db, user_create=user_in)
    
    authenticated_user = crud.authenticate(session=db, email=email, password=password)
    
    assert authenticated_user is not None
    assert authenticated_user.is_active is False


def test_update_user_email(db: Session):
    user = create_random_user(db)
    new_email = random_email()
    user_update = UserUpdate(email=new_email)
    
    updated_user = crud.update_user(session=db, db_user=user, user_in=user_update)
    
    assert updated_user.email == new_email
    assert updated_user.id == user.id


def test_update_user_password(db: Session):
    import time
    user = create_random_user(db)
    original_hash = user.hashed_password
    time.sleep(0.1)  # Ensure different timestamp for password generation
    new_password = f"newpassword_{int(time.time() * 1000000)}"
    user_update = UserUpdate(password=new_password)
    
    updated_user = crud.update_user(session=db, db_user=user, user_in=user_update)
    
    assert updated_user.hashed_password != original_hash
    
    authenticated_user = crud.authenticate(
        session=db, email=updated_user.email, password=new_password
    )
    assert authenticated_user is not None


def test_update_user_full_name(db: Session):
    user = create_random_user(db)
    new_full_name = "Updated Full Name"
    user_update = UserUpdate(full_name=new_full_name)
    
    updated_user = crud.update_user(session=db, db_user=user, user_in=user_update)
    
    assert updated_user.full_name == new_full_name
    assert updated_user.id == user.id


def test_update_user_is_superuser(db: Session):
    user = create_random_user(db)
    user_update = UserUpdate(is_superuser=True)
    
    updated_user = crud.update_user(session=db, db_user=user, user_in=user_update)
    
    assert updated_user.is_superuser is True
    assert updated_user.id == user.id


def test_update_user_is_active(db: Session):
    user = create_random_user(db)
    user_update = UserUpdate(is_active=False)
    
    updated_user = crud.update_user(session=db, db_user=user, user_in=user_update)
    
    assert updated_user.is_active is False
    assert updated_user.id == user.id


def test_update_user_partial_update(db: Session):
    user = create_random_user(db)
    original_email = user.email
    original_full_name = user.full_name
    
    new_full_name = "Partially Updated Name"
    user_update = UserUpdate(full_name=new_full_name)
    
    updated_user = crud.update_user(session=db, db_user=user, user_in=user_update)
    
    assert updated_user.full_name == new_full_name
    assert updated_user.email == original_email


def test_update_user_empty_update(db: Session):
    user = create_random_user(db)
    original_email = user.email
    original_full_name = user.full_name
    
    user_update = UserUpdate()
    
    updated_user = crud.update_user(session=db, db_user=user, user_in=user_update)
    
    assert updated_user.email == original_email
    assert updated_user.full_name == original_full_name


def test_create_user_duplicate_email(db: Session):
    email = random_email()
    password1 = random_lower_string()
    password2 = random_lower_string()
    
    user_in1 = UserCreate(email=email, password=password1)
    user_in2 = UserCreate(email=email, password=password2)
    
    crud.create_user(session=db, user_create=user_in1)
    
    with pytest.raises(Exception):
        crud.create_user(session=db, user_create=user_in2)


def test_create_user_with_all_fields(db: Session):
    email = f"test_all_fields_{random_lower_string()}@example.com"
    password = f"password_{random_lower_string()}"
    full_name = "Test User Full Name"

    user_in = UserCreate(
        email=email,
        password=password,
        full_name=full_name,
        is_superuser=True,
        is_active=True
    )

    user = crud.create_user(session=db, user_create=user_in)
    
    assert user.email == email
    assert user.full_name == full_name
    assert user.is_superuser is True
    assert user.is_active is True
    assert user.hashed_password != password


def test_user_password_hashing_consistency(db: Session):
    email = f"test_hash_consistency_{random_lower_string()}@example.com"
    password = f"password_{random_lower_string()}"
    user_in = UserCreate(email=email, password=password)

    user = crud.create_user(session=db, user_create=user_in)
    
    from app.core.security import verify_password
    assert verify_password(password, user.hashed_password) is True
    assert verify_password("wrongpassword", user.hashed_password) is False
