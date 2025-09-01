from unittest.mock import patch
from app.schemas.conversation import ModeratedMessage
from app.schemas.moderation import ModerationCategories
from app.schemas.openai.response.moderation import ModerationCategoryScores


@patch("app.routers.moderation.OpenaiApiService")
def test_valid_request(mock_openai_service, client, valid_api_key):
    # Mock the OpenaiApiService's moderate_message method
    mock_service_instance = mock_openai_service.return_value
    mock_service_instance.moderate_message.return_value = ModeratedMessage(
        message_id="test-message-id-123",
        content="This is a test message.",
        category_scores=ModerationCategoryScores(harassment=0.1, violence=0.0),
    )

    # Prepare request data
    request_data = {
        "content": "This is a test message.",
        "categories": ["harassment", "violence"],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": valid_api_key}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["message_id"] == "test-message-id-123"
    assert response_data["content"] == "This is a test message."
    assert response_data["category_scores"] == {"harassment": 0.1, "violence": 0.0}


def test_invalid_api_key(client):
    # Prepare request data
    request_data = {
        "content": "This is a test message.",
        "categories": ["harassment", "violence"],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": "invalid_api_key"}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid API key"}


def test_missing_authorization_header(client):
    # Prepare request data
    request_data = {
        "content": "This is a test message.",
        "categories": ["harassment", "violence"],
        "message_id": "test-message-id-123",
    }

    response = client.post("/moderate", json=request_data)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid API key"}


def test_invalid_category(client, valid_api_key):
    # Prepare request data with an invalid category
    request_data = {
        "content": "This is a test message.",
        "categories": ["invalid_category"],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": valid_api_key}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 400
    assert response.json() == {
        "detail": f"Invalid category: invalid_category. Available categories: {[e.value for e in ModerationCategories]}"
    }


@patch("app.routers.moderation.OpenaiApiService")
def test_moderation_exception(mock_openai_service, client, valid_api_key):
    # Mock the OpenaiApiService to raise an exception
    mock_service_instance = mock_openai_service.return_value
    mock_service_instance.moderate_message.side_effect = Exception("Mocked exception")

    # Prepare request data
    request_data = {
        "content": "This is a test message.",
        "categories": ["harassment"],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": valid_api_key}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 500
    assert response.json() == {"detail": "Mocked exception"}


@patch("app.routers.moderation.OpenaiApiService")
def test_moderation_returns_none(mock_openai_service, client, valid_api_key):
    # Mock the OpenaiApiService to return None
    mock_service_instance = mock_openai_service.return_value
    mock_service_instance.moderate_message.return_value = None

    # Prepare request data
    request_data = {
        "content": "This is a test message.",
        "categories": ["harassment"],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": valid_api_key}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 500
    assert response.json() == {"detail": "Message moderation failed"}


def test_missing_content_in_request(client, valid_api_key):
    # Prepare request data with missing 'content'
    request_data = {
        "categories": ["harassment", "violence"],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": valid_api_key}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 422  # Unprocessable Entity
    # Check the detail of the validation error
    assert response.json()["detail"][0]["loc"] == ["body", "content"]
    assert response.json()["detail"][0]["msg"] == "Field required"


@patch("app.routers.moderation.OpenaiApiService")
def test_empty_categories_list(mock_openai_service, client, valid_api_key):
    # Mock the OpenaiApiService's moderate_message method
    mock_service_instance = mock_openai_service.return_value
    mock_service_instance.moderate_message.return_value = ModeratedMessage(
        message_id="test-message-id-123",
        content="This is a test message.",
        category_scores=ModerationCategoryScores(),
    )

    # Prepare request data with an empty categories list
    request_data = {
        "content": "This is a test message.",
        "categories": [],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": valid_api_key}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 200
    response_data = response.json()
    assert response_data["category_scores"] == {}


@patch("app.routers.moderation.OpenaiApiService")
def test_unexpected_exception(mock_openai_service, client, valid_api_key):
    # Mock the OpenaiApiService to raise an unexpected exception
    mock_service_instance = mock_openai_service.return_value
    mock_service_instance.moderate_message.side_effect = ValueError("Unexpected error")

    # Prepare request data
    request_data = {
        "content": "This is a test message.",
        "categories": ["harassment"],
        "message_id": "test-message-id-123",
    }

    headers = {"Authorization": valid_api_key}

    response = client.post("/moderate", json=request_data, headers=headers)

    assert response.status_code == 500
    assert response.json() == {"detail": "Unexpected error"}
