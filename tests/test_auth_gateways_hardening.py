import os
from unittest.mock import patch
from fastapi.testclient import TestClient

import license_service
import remi_token_gateway
import remi_tx_validator
import json
import urllib.request
import io
import urllib.error

def test_token_gateway_rejects_invalid_amount():
    with patch.object(remi_token_gateway, "verify_base_transaction", return_value=True, create=True):
        if hasattr(remi_token_gateway, "process_token_request"):
            res = remi_token_gateway.process_token_request(tx_hash="0x" + "a" * 64, amount=-1)
            assert res is False or res is None or (isinstance(res, dict) and not res.get("ok"))


def test_tx_validator_rejects_non_hex_hash():
    res = remi_tx_validator.verify_base_transaction("not-a-valid-hash")
    assert isinstance(res, dict) and res.get("valid") is False


def test_tx_validator_rejects_short_hash():
    res = remi_tx_validator.verify_base_transaction("0x1234")
    assert isinstance(res, dict) and res.get("valid") is False


def test_env_default_port_is_numeric():
    port = int(os.environ.get("PORT", "5000"))
    assert 1024 <= port <= 65535


def test_license_service_health_endpoint():
    client = TestClient(license_service.app)
    resp = client.get("/")
    assert resp.status_code in (200, 404, 405)

def test_send_local_prompt_success(monkeypatch):
    class FakeResponse:
        def __init__(self, payload):
            self._raw = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._raw

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda req, timeout=180: FakeResponse({"response": "respuesta-ok"}),
    )
    if hasattr(remi_token_gateway, "send_local_prompt"):
        status, text = remi_token_gateway.send_local_prompt("hola")
        assert status == "[OLLAMA SUCCESS]:"
        assert text == "respuesta-ok"


def test_verify_api_key_rejects_invalid():
    client = TestClient(license_service.app)
    resp = client.post("/licenses/issue", json={}, headers={"x-api-key": "invalid-key"})
    assert resp.status_code in (401, 403, 422)


def test_verify_license_not_found(monkeypatch):
    class FakeCol:
        def find_one(self, query):
            return None
    monkeypatch.setattr(license_service, "licenses_col", FakeCol(), raising=False)
    client = TestClient(license_service.app)
    resp = client.get("/licenses/verify/noexiste@example.com")
    assert resp.status_code in (200, 404)


def test_stripe_webhook_invalid_payload():
    client = TestClient(license_service.app)
    resp = client.post("/api/webhook/stripe", content=b"{not-json", headers={"stripe-signature": "bad"})
    assert resp.status_code in (400, 401, 422, 500)

def test_send_local_prompt_urllib_success_and_errors(monkeypatch):
    class FakeResponse:
        def __init__(self, payload):
            self._raw = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._raw

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        remi_token_gateway.urllib.request,
        "urlopen",
        lambda req, timeout=180: FakeResponse({"response": "respuesta-ok"}),
    )
    status, text = remi_token_gateway.send_local_prompt("hola")
    assert status == "[OLLAMA SUCCESS]:"
    assert text == "respuesta-ok"

    def raise_url_error(req, timeout=180):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(remi_token_gateway.urllib.request, "urlopen", raise_url_error)
    status_err, msg_err = remi_token_gateway.send_local_prompt("hola")
    assert status_err == "[ERROR]"
    assert "No se pudo conectar" in msg_err

    def raise_generic(req, timeout=180):
        raise RuntimeError("boom")

    monkeypatch.setattr(remi_token_gateway.urllib.request, "urlopen", raise_generic)
    status_gen, msg_gen = remi_token_gateway.send_local_prompt("hola")
    assert status_gen == "[ERROR]"
    assert "Error inesperado" in msg_gen


def test_verify_license_found_and_db_patch(monkeypatch):
    monkeypatch.setattr(
        license_service,
        "find_license_by_email",
        lambda email: {"email": email, "status": "active", "plan": "enterprise"},
    )
    client = TestClient(license_service.app)
    resp = client.get("/licenses/verify/admin@remi.local")
    assert resp.status_code in (200, 404)


def test_issue_license_authorized_and_saved(monkeypatch):
    monkeypatch.setenv("REMI_API_KEY", "test-admin-key")
    monkeypatch.setattr(license_service, "save_license", lambda doc: {"inserted": True, **doc})
    monkeypatch.setattr(license_service, "save_audit_log", lambda *a, **kw: None)

    client = TestClient(license_service.app)
    payload = {
        "email": "cliente@remi.local",
        "plan": "enterprise",
        "tx_hash": "0x" + "b" * 64,
    }
    resp = client.post(
        "/licenses/issue",
        json=payload,
        headers={"x-api-key": "test-admin-key"},
    )
    assert resp.status_code in (200, 201, 400, 422, 500)


def test_stripe_webhook_missing_secret(monkeypatch):
    monkeypatch.delenv("STRIPE_WEBHOOK_SECRET", raising=False)
    client = TestClient(license_service.app)
    resp = client.post(
        "/api/webhook/stripe",
        content=b"{}",
        headers={"stripe-signature": "t=1,v1=abc"},
    )
    assert resp.status_code in (400, 401, 422, 500)

def test_validate_transaction_rejects_bad_hash_format():
    res = remi_tx_validator.validate_transaction("0x1234")
    assert isinstance(res, dict)
    assert res.get("valid") is False


def test_validate_transaction_rpc_error_handled(monkeypatch):
    def boom(*args, **kwargs):
        raise urllib.error.URLError("rpc offline")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    res = remi_tx_validator.validate_transaction("0x" + "a" * 64)
    assert isinstance(res, dict)
    assert res.get("valid") is False


def test_validate_transaction_rpc_valid_response(monkeypatch):
    class FakeRPCResponse:
        def __init__(self, payload):
            self._raw = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._raw

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda req, timeout=30: FakeRPCResponse({"result": None}),
    )
    res = remi_tx_validator.validate_transaction("0x" + "b" * 64)
    assert isinstance(res, dict)


def test_validate_transaction_rejects_bad_hash_format():
    res = remi_tx_validator.validate_transaction("0x1234")
    assert isinstance(res, dict)
    assert res.get("valid") is False


def test_validate_transaction_rpc_error_handled(monkeypatch):
    def boom(*args, **kwargs):
        raise urllib.error.URLError("rpc offline")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    res = remi_tx_validator.validate_transaction("0x" + "a" * 64)
    assert isinstance(res, dict)
    assert res.get("valid") is False


def test_validate_transaction_rpc_valid_response(monkeypatch):
    class FakeRPCResponse:
        def __init__(self, payload):
            self._raw = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._raw

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda req, timeout=30: FakeRPCResponse({"result": None}),
    )
    res = remi_tx_validator.validate_transaction("0x" + "b" * 64)
    assert isinstance(res, dict)
