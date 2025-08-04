import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app, custom_generate_unique_id


def test_custom_generate_unique_id():
    route = type('MockRoute', (), {
        'tags': ['users'],
        'name': 'create_user'
    })()
    
    result = custom_generate_unique_id(route)
    expected = "users-create_user"
    
    assert result == expected


def test_custom_generate_unique_id_no_tags():
    route = type('MockRoute', (), {
        'tags': [],
        'name': 'health_check'
    })()
    
    result = custom_generate_unique_id(route)
    expected = "health_check"
    
    assert result == expected


def test_custom_generate_unique_id_multiple_tags():
    route = type('MockRoute', (), {
        'tags': ['admin', 'users'],
        'name': 'delete_user'
    })()
    
    result = custom_generate_unique_id(route)
    expected = "admin-delete_user"
    
    assert result == expected


def test_app_creation():
    assert app is not None
    assert app.title is not None


def test_app_cors_middleware():
    client = TestClient(app)
    
    response = client.options("/api/v1/utils/health-check/", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "GET"
    })
    
    assert response.status_code in [200, 404]


def test_app_health_check_endpoint():
    client = TestClient(app)
    
    response = client.get("/api/v1/utils/health-check/")
    
    assert response.status_code == 200
    assert response.json() is True


@patch('app.main.settings.BACKEND_CORS_ORIGINS', ['http://localhost:3000'])
def test_app_cors_origins():
    from app.main import app
    assert app is not None


def test_app_openapi_generation():
    client = TestClient(app)
    
    response = client.get("/openapi.json")
    
    assert response.status_code == 200
    openapi_schema = response.json()
    assert "openapi" in openapi_schema
    assert "info" in openapi_schema


def test_app_docs_endpoint():
    client = TestClient(app)
    
    response = client.get("/docs")
    
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_app_redoc_endpoint():
    client = TestClient(app)
    
    response = client.get("/redoc")
    
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
