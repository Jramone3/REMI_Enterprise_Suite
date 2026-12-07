import pytest
from unittest.mock import MagicMock

@pytest.fixture(autouse=True)
def mock_mongo_client(monkeypatch):
    mock_client = MagicMock()
    mock_db = MagicMock()
    mock_collection = MagicMock()
    mock_collection.find_one.return_value = None
    mock_db.__getitem__.return_value = mock_collection
    mock_client.__getitem__.return_value = mock_db
    monkeypatch.setattr("auth_gateways.db.MongoClient", lambda *args, **kwargs: mock_client)
    return mock_client
