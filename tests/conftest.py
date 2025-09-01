import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.hmac_api_key_service import HMACAPIKeyService


@pytest.fixture(scope="session")
def client():
    """Fixture for creating a TestClient for the FastAPI app."""
    return TestClient(app)


@pytest.fixture(scope="session")
def api_key_service():
    """Fixture for creating an instance of HMACAPIKeyService."""
    return HMACAPIKeyService(secret_key="safe-foxy")


@pytest.fixture(scope="session")
def valid_api_key(api_key_service):
    """Fixture for generating a valid API key using the api_key_service."""
    return api_key_service.generate_api_key()


@pytest.fixture(autouse=True)
def set_openai_api_key(monkeypatch):
    """Fixture for setting the OPENAI_API_KEY environment variable."""
    monkeypatch.setenv("OPENAI_API_KEY", "test_api_key")
