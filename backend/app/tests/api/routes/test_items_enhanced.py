import pytest
import uuid
from fastapi.testclient import TestClient

from app.main import app
from app.tests.utils.utils import random_lower_string, get_superuser_token_headers
from app.tests.utils.user import create_random_user, user_authentication_headers


client = TestClient(app)


def test_read_items_superuser():
    headers = get_superuser_token_headers(client)
    
    response = client.get("/api/v1/items/", headers=headers)
    
    assert response.status_code == 200
    items_data = response.json()
    assert "data" in items_data
    assert "count" in items_data
    assert isinstance(items_data["data"], list)
    assert isinstance(items_data["count"], int)


def test_read_items_normal_user(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    response = client.get("/api/v1/items/", headers=headers)
    
    assert response.status_code == 200
    items_data = response.json()
    assert "data" in items_data
    assert "count" in items_data


def test_read_items_no_auth():
    response = client.get("/api/v1/items/")
    
    assert response.status_code == 401


def test_read_items_pagination():
    headers = get_superuser_token_headers(client)
    
    response = client.get("/api/v1/items/?skip=0&limit=5", headers=headers)
    
    assert response.status_code == 200
    items_data = response.json()
    assert len(items_data["data"]) <= 5


def test_create_item(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    title = random_lower_string()
    description = random_lower_string()
    
    item_data = {
        "title": title,
        "description": description
    }
    
    response = client.post("/api/v1/items/", json=item_data, headers=headers)
    
    assert response.status_code == 200
    created_item = response.json()
    assert created_item["title"] == title
    assert created_item["description"] == description
    assert created_item["owner_id"] == str(user.id)


def test_create_item_minimal(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    title = random_lower_string()
    
    item_data = {
        "title": title
    }
    
    response = client.post("/api/v1/items/", json=item_data, headers=headers)
    
    assert response.status_code == 200
    created_item = response.json()
    assert created_item["title"] == title
    assert created_item["description"] is None


def test_create_item_no_auth():
    item_data = {
        "title": "Test Item",
        "description": "Test Description"
    }
    
    response = client.post("/api/v1/items/", json=item_data)
    
    assert response.status_code == 401


def test_create_item_invalid_data():
    headers = get_superuser_token_headers(client)
    
    item_data = {
        "title": "",
        "description": "Test Description"
    }
    
    response = client.post("/api/v1/items/", json=item_data, headers=headers)
    
    assert response.status_code == 422


def test_read_item_owner(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    response = client.get(f"/api/v1/items/{item_id}", headers=headers)
    
    assert response.status_code == 200
    item = response.json()
    assert item["id"] == item_id
    assert item["title"] == item_data["title"]


def test_read_item_superuser(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    user_headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=user_headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    superuser_headers = get_superuser_token_headers(client)
    response = client.get(f"/api/v1/items/{item_id}", headers=superuser_headers)
    
    assert response.status_code == 200
    item = response.json()
    assert item["id"] == item_id


def test_read_item_not_owner(db):
    password = "testpassword"
    user1 = create_random_user(db, password=password)
    user2 = create_random_user(db, password=password)
    
    user1_headers = user_authentication_headers(
        client=client, email=user1.email, password=password
    )
    user2_headers = user_authentication_headers(
        client=client, email=user2.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=user1_headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    response = client.get(f"/api/v1/items/{item_id}", headers=user2_headers)
    
    assert response.status_code == 400
    assert "Not enough permissions" in response.json()["detail"]


def test_read_item_not_found():
    headers = get_superuser_token_headers(client)
    fake_id = uuid.uuid4()
    
    response = client.get(f"/api/v1/items/{fake_id}", headers=headers)
    
    assert response.status_code == 404
    assert "Item not found" in response.json()["detail"]


def test_update_item_owner(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    new_title = random_lower_string()
    update_data = {
        "title": new_title
    }
    
    response = client.put(f"/api/v1/items/{item_id}", json=update_data, headers=headers)
    
    assert response.status_code == 200
    updated_item = response.json()
    assert updated_item["title"] == new_title
    assert updated_item["description"] == item_data["description"]


def test_update_item_superuser(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    user_headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=user_headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    new_title = random_lower_string()
    update_data = {
        "title": new_title
    }
    
    superuser_headers = get_superuser_token_headers(client)
    response = client.put(f"/api/v1/items/{item_id}", json=update_data, headers=superuser_headers)
    
    assert response.status_code == 200
    updated_item = response.json()
    assert updated_item["title"] == new_title


def test_update_item_not_owner(db):
    password = "testpassword"
    user1 = create_random_user(db, password=password)
    user2 = create_random_user(db, password=password)
    
    user1_headers = user_authentication_headers(
        client=client, email=user1.email, password=password
    )
    user2_headers = user_authentication_headers(
        client=client, email=user2.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=user1_headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    update_data = {
        "title": random_lower_string()
    }
    
    response = client.put(f"/api/v1/items/{item_id}", json=update_data, headers=user2_headers)
    
    assert response.status_code == 400
    assert "Not enough permissions" in response.json()["detail"]


def test_update_item_not_found():
    headers = get_superuser_token_headers(client)
    fake_id = uuid.uuid4()
    
    update_data = {
        "title": "Updated Title"
    }
    
    response = client.put(f"/api/v1/items/{fake_id}", json=update_data, headers=headers)
    
    assert response.status_code == 404
    assert "Item not found" in response.json()["detail"]


def test_delete_item_owner(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    response = client.delete(f"/api/v1/items/{item_id}", headers=headers)
    
    assert response.status_code == 200
    assert "Item deleted successfully" in response.json()["message"]


def test_delete_item_superuser(db):
    password = "testpassword"
    user = create_random_user(db, password=password)
    user_headers = user_authentication_headers(
        client=client, email=user.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=user_headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    superuser_headers = get_superuser_token_headers(client)
    response = client.delete(f"/api/v1/items/{item_id}", headers=superuser_headers)
    
    assert response.status_code == 200
    assert "Item deleted successfully" in response.json()["message"]


def test_delete_item_not_owner(db):
    password = "testpassword"
    user1 = create_random_user(db, password=password)
    user2 = create_random_user(db, password=password)
    
    user1_headers = user_authentication_headers(
        client=client, email=user1.email, password=password
    )
    user2_headers = user_authentication_headers(
        client=client, email=user2.email, password=password
    )
    
    item_data = {
        "title": random_lower_string(),
        "description": random_lower_string()
    }
    
    create_response = client.post("/api/v1/items/", json=item_data, headers=user1_headers)
    created_item = create_response.json()
    item_id = created_item["id"]
    
    response = client.delete(f"/api/v1/items/{item_id}", headers=user2_headers)
    
    assert response.status_code == 400
    assert "Not enough permissions" in response.json()["detail"]


def test_delete_item_not_found():
    headers = get_superuser_token_headers(client)
    fake_id = uuid.uuid4()
    
    response = client.delete(f"/api/v1/items/{fake_id}", headers=headers)
    
    assert response.status_code == 404
    assert "Item not found" in response.json()["detail"]
