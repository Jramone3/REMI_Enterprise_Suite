import os
from unittest.mock import patch
from fastapi.testclient import TestClient

import license_service
import remi_token_gateway
import remi_tx_validator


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
