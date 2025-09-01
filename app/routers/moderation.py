import os
from typing import Any

from fastapi import HTTPException, APIRouter, Header

from app.schemas.conversation import Message, ModeratedMessage
from app.schemas.moderation import ModerationCategories, ModerationRequest
from app.schemas.openai.response.moderation import ModerationCategoryScores
from app.services.hmac_api_key_service import HMACAPIKeyService
from app.services.openai_api_service import (
    OpenaiApiService,
)

router = APIRouter()
api_key_service = HMACAPIKeyService(secret_key="safe-foxy")


@router.post(
    "/moderate", response_model=ModeratedMessage, response_model_exclude_none=True
)
async def moderate_content(
    moderation_request: ModerationRequest, authorization: str = Header(None)
) -> ModeratedMessage:
    """
    API endpoint to moderate content based on specified categories using OpenAI's moderation API.

    Args:
        moderation_request (ModerationRequest): The request body
        authorization (str): The API key passed in the Authorization header.

    Returns:
        ModeratedMessage: A response model that includes the message ID, original content, and the
                          moderation scores filtered by category.

    Raises:
        HTTPException: If the API key is invalid (401), the category is invalid (400), or an internal
                       server error occurs during the moderation process (500).
    """
    openai_api_service = OpenaiApiService(api_key=os.getenv("OPENAI_API_KEY"))

    if not api_key_service.validate_api_key(authorization):
        raise HTTPException(status_code=401, detail="Invalid API key")
    available_categories = [e.value for e in ModerationCategories]
    for category in moderation_request.categories:
        if category not in available_categories:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid category: {category}. Available categories: {available_categories}",
            )

    try:
        message = Message(
            role_idx=0,
            content=moderation_request.content,
            message_id=moderation_request.message_id,
        )
        moderation_result: Any = openai_api_service.moderate_message(
            message, moderation_request.categories
        )
        if not moderation_result:
            raise ValueError("Message moderation failed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    filtered_scores = {
        category: getattr(moderation_result.category_scores, category)
        for category in moderation_request.categories
    }

    return ModeratedMessage(
        message_id=moderation_request.message_id,
        content=moderation_request.content,
        category_scores=ModerationCategoryScores(**filtered_scores),
    )
