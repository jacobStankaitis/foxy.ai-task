import pytest
import requests
from pydantic import ValidationError

from app.services.openai_api_service import OpenaiApiService
from app.schemas.conversation import Message, ModeratedMessage
from app.schemas.openai.response.moderation import ModerationCategoryScores
from app.logger import setup_logger

logger = setup_logger()

# Fixtures
@pytest.fixture
def message():
    return Message(
        message_id="message1",
        content="This is a test message.",
        role_idx=0,
    )


@pytest.fixture
def categories():
    return ["harassment", "violence"]


# Tests
def test_init_with_api_key():
    service = OpenaiApiService(api_key="test_api_key")
    assert service.api_key == "test_api_key"
    assert isinstance(service.session, requests.Session)


def test_init_without_api_key(caplog):
    with pytest.raises(ValueError) as excinfo:
        OpenaiApiService(api_key=None)
    assert "OpenAI API key not found." in str(excinfo.value)
    assert "OpenAI API key is required." in caplog.text


def test_create_session_with_retries(monkeypatch):
    class MockSession:
        def __init__(self):
            self.mount_called_with = []

        def mount(self, prefix, adapter):
            self.mount_called_with.append((prefix, adapter))

    def mock_requests_session():
        return MockSession()

    monkeypatch.setattr("requests.Session", mock_requests_session)

    service = OpenaiApiService(api_key="test_api_key")
    session = service.create_session_with_retries()
    assert isinstance(session, MockSession)
    assert len(session.mount_called_with) == 1
    assert session.mount_called_with[0][0] == "https://"


def test_create_session_with_retries_settings(monkeypatch):
    class MockRetry:
        def __init__(self, total, backoff_factor, status_forcelist):
            self.total = total
            self.backoff_factor = backoff_factor
            self.status_forcelist = status_forcelist

    class MockAdapter:
        def __init__(self, max_retries):
            self.max_retries = max_retries

    class MockSession:
        def __init__(self):
            self.mount_called_with = []

        def mount(self, prefix, adapter):
            self.mount_called_with.append((prefix, adapter))

    def mock_retry(*args, **kwargs):
        return MockRetry(*args, **kwargs)

    def mock_http_adapter(max_retries):
        return MockAdapter(max_retries)

    def mock_requests_session():
        return MockSession()

    monkeypatch.setattr("app.services.openai_api_service.Retry", mock_retry)
    monkeypatch.setattr(
        "app.services.openai_api_service.HTTPAdapter", mock_http_adapter
    )
    monkeypatch.setattr("requests.Session", mock_requests_session)

    service = OpenaiApiService(api_key="test_api_key")
    session = service.create_session_with_retries()

    # Assertions
    assert isinstance(session, MockSession)
    assert len(session.mount_called_with) == 1
    prefix, adapter = session.mount_called_with[0]
    assert prefix == "https://"
    assert isinstance(adapter, MockAdapter)
    assert isinstance(adapter.max_retries, MockRetry)
    retry = adapter.max_retries
    assert retry.total == 5
    assert retry.backoff_factor == 1
    assert retry.status_forcelist == [429, 500, 502, 503, 504]


def test_post_success(monkeypatch):
    # Mock the session's post method
    def mock_session_post(url, headers, json):
        # Store call parameters for assertions
        mock_session_post.called = True
        mock_session_post.call_args = (url, headers, json)

        class MockResponse:
            def raise_for_status(self):
                pass

        return MockResponse()

    class MockSession:
        def post(self, url, headers, json):
            return mock_session_post(url, headers, json)

    service = OpenaiApiService(api_key="test_api_key")
    service.session = MockSession()

    response = service.post(
        url="https://api.openai.com/v1/moderations",
        data={"input": "test message"},
    )

    # Assertions
    assert response is not None
    assert getattr(mock_session_post, "called", False)
    url, headers, json_data = mock_session_post.call_args
    assert url == "https://api.openai.com/v1/moderations"
    assert headers == {
        "Authorization": "Bearer test_api_key",
        "Content-Type": "application/json",
    }
    assert json_data == {"input": "test message"}


def test_post_failure(monkeypatch, caplog):
    # Mock the session's post method to raise an exception
    def mock_session_post(url, headers, json):
        raise requests.RequestException("Test exception")

    class MockSession:
        def post(self, url, headers, json):
            return mock_session_post(url, headers, json)

    service = OpenaiApiService(api_key="test_api_key")
    service.session = MockSession()

    with pytest.raises(requests.RequestException):
        service.post(
            url="https://api.openai.com/v1/moderations",
            data={"input": "test message"},
        )
    assert (
        "Request to https://api.openai.com/v1/moderations failed: Test exception"
        in caplog.text
    )


def test_make_moderation_request(monkeypatch):
    # Mock the post method
    def mock_post(self, url, data, headers=None):
        class MockResponse:
            def raise_for_status(self):
                pass

        mock_post.called = True
        mock_post.call_args = (url, data, headers)
        return MockResponse()

    monkeypatch.setattr(OpenaiApiService, "post", mock_post)

    service = OpenaiApiService(api_key="test_api_key")
    response = service.make_moderation_request("test message")

    # Assertions
    assert response is not None
    assert getattr(mock_post, "called", False)
    url, data, headers_used = mock_post.call_args
    assert url == "https://api.openai.com/v1/moderations"
    assert data == {"input": "test message"}


def test_moderate_message_success(monkeypatch, message, categories):
    # Mock the make_moderation_request method
    def mock_make_moderation_request(self, message_content):
        class MockResponse:
            def json(self):
                return {
                    "results": [
                        {
                            "category_scores": {
                                "harassment": 0.7,
                                "violence": 0.2,
                            },
                            "categories": {
                                "harassment": True,
                                "violence": False,
                            },
                            "flagged": True,
                        }
                    ]
                }

        return MockResponse()

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert isinstance(result, ModeratedMessage)
    assert result.message_id == message.message_id
    assert result.content == message.content
    assert result.category_scores.harassment == 0.7
    assert result.category_scores.violence == 0.2


def test_moderate_message_no_results(monkeypatch, message, categories, caplog):
    # Mock the make_moderation_request method to return no results
    def mock_make_moderation_request(self, message_content):
        class MockResponse:
            def json(self):
                return {"results": []}

        return MockResponse()

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert result is None
    assert (
        f"Message skipped due to bad response message id: {message.message_id}"
        in caplog.text
    )


def test_moderate_message_exception(monkeypatch, message, categories, caplog):
    # Mock the make_moderation_request method to raise an exception
    def mock_make_moderation_request(self, message_content):
        raise requests.RequestException("Test exception")

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert result is None
    assert "Failed to moderate messages batch: Test exception" in caplog.text


def test_moderate_message_invalid_category(monkeypatch, message):
    # Mock the make_moderation_request method
    def mock_make_moderation_request(self, message_content):
        class MockResponse:
            def json(self):
                return {
                    "results": [
                        {
                            "category_scores": {
                                "harassment": 0.5,
                            },
                            "categories": {
                                "harassment": True,
                            },
                            "flagged": True,
                        }
                    ]
                }

        return MockResponse()

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    categories = ["invalid_category"]
    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert isinstance(result, ModeratedMessage)
    assert result.category_scores == ModerationCategoryScores()


def test_moderate_message_category_mapping(monkeypatch, message):
    # Mock the make_moderation_request method for 'self-harm' category
    def mock_make_moderation_request(self, message_content):
        class MockResponse:
            def json(self):
                return {
                    "results": [
                        {
                            "category_scores": {
                                "self-harm": 0.9,
                            },
                            "categories": {
                                "self-harm": True,
                            },
                            "flagged": True,
                        }
                    ]
                }

        return MockResponse()

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    categories = ["self_harm"]
    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert isinstance(result, ModeratedMessage)
    assert result.category_scores.self_harm == 0.9


def test_moderate_message_response_none(monkeypatch, message, categories, caplog):
    # Mock the make_moderation_request method to return None
    def mock_make_moderation_request(self, message_content):
        return None

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert result is None
    assert (
        f"Message skipped due to bad response message id: {message.message_id}"
        in caplog.text
    )


def test_moderate_message_missing_category_scores(monkeypatch, message, categories):
    # Mock the make_moderation_request method with missing 'category_scores'
    def mock_make_moderation_request(self, message_content):
        class MockResponse:
            def json(self):
                return {
                    "results": [
                        {
                            # 'category_scores' key is missing
                            "categories": {
                                "harassment": True,
                            },
                            "flagged": True,
                        }
                    ]
                }

        return MockResponse()

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    service = OpenaiApiService(api_key="test_api_key")
    with pytest.raises(ValidationError):
        service.moderate_message(message, categories)


def test_moderate_message_empty_categories(monkeypatch, message):
    # Mock the make_moderation_request method
    def mock_make_moderation_request(self, message_content):
        class MockResponse:
            def json(self):
                return {
                    "results": [
                        {
                            "category_scores": {
                                "harassment": 0.5,
                                "violence": 0.1,
                            },
                            "categories": {
                                "harassment": True,
                                "violence": False,
                            },
                            "flagged": True,
                        }
                    ]
                }

        return MockResponse()

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    categories = []
    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert isinstance(result, ModeratedMessage)
    assert result.category_scores == ModerationCategoryScores()


def test_moderate_message_no_categories_in_response(monkeypatch, message, categories):
    # Mock the make_moderation_request method with empty 'category_scores'
    def mock_make_moderation_request(self, message_content):
        class MockResponse:
            def json(self):
                return {
                    "results": [
                        {
                            "category_scores": {},
                            "categories": {},
                            "flagged": False,
                        }
                    ]
                }

        return MockResponse()

    monkeypatch.setattr(
        OpenaiApiService, "make_moderation_request", mock_make_moderation_request
    )

    service = OpenaiApiService(api_key="test_api_key")
    result = service.moderate_message(message, categories)

    # Assertions
    assert isinstance(result, ModeratedMessage)
    assert result.category_scores == ModerationCategoryScores()
