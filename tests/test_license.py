# tests/test_license.py
import sys
import os
from unittest.mock import patch

# Añadir la raíz al path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import mongomock

# Parcheamos MongoClient globalmente para que use mongomock en todos los tests de este archivo
with patch("auth_gateways.db.MongoClient", mongomock.MongoClient):
    from auth_gateways.license_service import app
    from fastapi.testclient import TestClient

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

def test_verify_nonexistent_license():
    with patch("auth_gateways.license_service.find_license_by_email", return_value=None):
        response = client.get("/licenses/verify/fake@client.com")
        assert response.status_code == 404

def test_verify_existing_license_masks_key():
    fake_record = {
        "email": "cliente@empresa.com",
        "license": "REMI-1234-5678-9XYZ",
        "tier": "enterprise",
        "status": "ACTIVE",
        "expires": "2027-12-31",
    }
    with patch("auth_gateways.license_service.find_license_by_email", return_value=fake_record):
        response = client.get("/licenses/verify/cliente@empresa.com")
        assert response.status_code == 200
        body = response.json()
        assert body["email"] == "cliente@empresa.com"
        assert body["masked_license"] == "****-****-****-9XYZ"
        assert body["tier"] == "enterprise"
        assert body["status"] == "ACTIVE"
        assert body["expires"] == "2027-12-31"

def test_verify_short_license_key_masks_as_stars():
    fake_record = {
        "email": "corto@empresa.com",
        "license": "ABC",
        "tier": "standard",
        "status": "ACTIVE",
        "expires": None,
    }
    with patch("auth_gateways.license_service.find_license_by_email", return_value=fake_record):
        response = client.get("/licenses/verify/corto@empresa.com")
        assert response.status_code == 200
        assert response.json()["masked_license"] == "****"

def test_health_check_returns_503_when_db_down():
    with patch("auth_gateways.license_service.ping_db", side_effect=RuntimeError("db down")):
        response = client.get("/")
        assert response.status_code == 503
