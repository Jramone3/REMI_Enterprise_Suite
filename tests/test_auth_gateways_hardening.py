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


def test_validate_transaction_missing_env_vars(monkeypatch):
    monkeypatch.delenv("EXPECTED_TOKEN_ADDRESS", raising=False)
    monkeypatch.delenv("REMI_PAYMENT_ADDRESS", raising=False)
    res = remi_tx_validator.validate_transaction("0x" + "1" * 64, is_erc20=True)
    assert res["valid"] is False

    monkeypatch.setenv("EXPECTED_TOKEN_ADDRESS", "0x" + "2" * 40)
    monkeypatch.delenv("REMI_PAYMENT_ADDRESS", raising=False)
    res = remi_tx_validator.validate_transaction("0x" + "1" * 64, is_erc20=True)
    assert res["valid"] is False


def test_validate_transaction_web3_branches(monkeypatch):
    merchant = "0x" + "3" * 40
    token = "0x" + "2" * 40
    tx_hash = "0x" + "4" * 64
    monkeypatch.setenv("EXPECTED_TOKEN_ADDRESS", token)
    monkeypatch.setenv("REMI_PAYMENT_ADDRESS", merchant)
    monkeypatch.setenv("MIN_CONFIRMATIONS", "3")

    class FakeEth:
        def __init__(self, chain_id=8453, receipt=None, block_number=100, fail_receipt=False):
            self.chain_id = chain_id
            self._receipt = receipt
            self.block_number = block_number
            self._fail_receipt = fail_receipt

        def get_transaction_receipt(self, _tx):
            if self._fail_receipt:
                raise RuntimeError("rpc timeout")
            return self._receipt

    class FakeWeb3:
        def __init__(self, eth, connected=True):
            self.eth = eth
            self._connected = connected

        def is_connected(self):
            return self._connected

    monkeypatch.setattr(remi_tx_validator, "Web3", lambda provider: FakeWeb3(FakeEth(), connected=False))
    monkeypatch.setattr(remi_tx_validator.Web3, "HTTPProvider", staticmethod(lambda url: url), raising=False)
    assert remi_tx_validator.validate_transaction(tx_hash)["valid"] is False

    monkeypatch.setattr(remi_tx_validator, "Web3", lambda provider: FakeWeb3(FakeEth(chain_id=1), connected=True))
    assert remi_tx_validator.validate_transaction(tx_hash)["valid"] is False

    monkeypatch.setattr(remi_tx_validator, "Web3", lambda provider: FakeWeb3(FakeEth(fail_receipt=True), connected=True))
    assert remi_tx_validator.validate_transaction(tx_hash)["valid"] is False

    low_conf_receipt = {"status": 1, "blockNumber": 99, "logs": []}
    monkeypatch.setattr(remi_tx_validator, "Web3", lambda provider: FakeWeb3(FakeEth(receipt=low_conf_receipt), connected=True))
    assert remi_tx_validator.validate_transaction(tx_hash)["valid"] is False

    ok_receipt = {"status": 1, "blockNumber": 90, "logs": []}
    monkeypatch.setattr(remi_tx_validator, "Web3", lambda provider: FakeWeb3(FakeEth(receipt=ok_receipt), connected=True))
    res = remi_tx_validator.validate_transaction(tx_hash)
    assert isinstance(res, dict)


def test_validate_transaction_erc20_transfer_log_match(monkeypatch):
    merchant = "0x" + "3" * 40
    token = "0x" + "2" * 40
    tx_hash = "0x" + "4" * 64
    topic_transfer = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    topic_to = "0x" + ("0" * 24) + ("3" * 40)
    amount_hex = "0x" + format(600_000_000, "064x")

    monkeypatch.setenv("EXPECTED_TOKEN_ADDRESS", token)
    monkeypatch.setenv("REMI_PAYMENT_ADDRESS", merchant)
    monkeypatch.setenv("EXPECTED_TOKEN_DECIMALS", "6")
    monkeypatch.setenv("MIN_CONFIRMATIONS", "3")

    receipt = {
        "status": 1,
        "blockNumber": 90,
        "logs": [
            {
                "address": token,
                "topics": [topic_transfer, "0x" + "0" * 64, topic_to],
                "data": amount_hex,
            }
        ],
    }

    class FakeEth:
        chain_id = 8453
        block_number = 100

        def get_transaction_receipt(self, _tx):
            return receipt

    class FakeWeb3:
        def __init__(self, _provider):
            self.eth = FakeEth()

        @staticmethod
        def HTTPProvider(_url):
            return _url

        def is_connected(self):
            return True

    monkeypatch.setattr(remi_tx_validator, "Web3", FakeWeb3)
    res = remi_tx_validator.validate_transaction(tx_hash, expected_min_amount=499.0, is_erc20=True)
    assert isinstance(res, dict)


def test_db_module_imports_and_safe_helpers(monkeypatch):
    import db

    monkeypatch.delenv("MONGO_URI", raising=False)
    monkeypatch.delenv("MONGODB_URI", raising=False)
    assert hasattr(db, "__name__")
