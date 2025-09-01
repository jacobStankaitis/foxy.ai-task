import logging
from typing import Optional, Any

import requests
from requests.adapters import HTTPAdapter
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
    after_log,
)
from urllib3 import Retry

from app.logger import setup_logger
from app.schemas.conversation import Message, ModeratedMessage, Conversation
from app.schemas.moderation import ModerationCategories
from app.schemas.openai.response.moderation import (
    ModerationResponse,
    ModerationCategoryScores,
)
from app.utils.response import is_rate_limit_error

logger = setup_logger()


class OpenaiApiService:
    def __init__(self, api_key: str | None) -> None:
        if not api_key:
            logger.error(
                "OpenAI API key is required. Set OPENAI_API_KEY in the environment."
            )
            raise ValueError("OpenAI API key not found.")
        self.api_key = api_key
        self.session = self.create_session_with_retries()

    def create_session_with_retries(self) -> requests.Session:
        """
        Creates and configures a `requests.Session` object with retry logic.

        Returns:
            requests.Session: A configured session object with retry handling.
        """
        logger.debug("Creating session")
        session = requests.Session()
        retries = Retry(
            total=5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retries)
        session.mount("https://", adapter)
        logger.debug("Session created")
        return session

    @retry(
        retry=retry_if_exception(is_rate_limit_error),
        stop=stop_after_attempt(10),
        wait=wait_exponential(min=1, max=60),
        after=after_log(logger, logging.WARNING),
    )
    def post(
        self,
        url: str,
        data: dict[str, Any],
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        """
        Sends a generic POST request with retry logic.
        Retries up to 10 times with exponential backoff if rate-limited (status code 429).

        Args:
            url (str): The API endpoint URL.
            data (dict): The data to send in the request body.
            headers (dict): Optional. Headers to include in the request. Default is None.

        Returns:
            requests.Response: The response object if the request is successful.
        """
        if headers is None:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
        try:
            response = self.session.post(url, headers=headers, json=data)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"Request to {url} failed: {e}")
            raise

    def make_moderation_request(self, message: str) -> requests.Response:
        """
        Sends a moderation request to the OpenAI API.

        Args:
            message (str): The message to moderate.

        Returns:
            requests.Response: The moderation response object.
        """
        url = "https://api.openai.com/v1/moderations"
        data = {"input": message}
        return self.post(url=url, data=data)

    def moderate_message(
        self, message: Message, categories: list[str]
    ) -> Optional[ModeratedMessage]:
        """
        Moderates a message and validates the result with Pydantic.
        """
        logger.debug(f"Requesting moderation for {message.message_id}")
        try:
            response = self.make_moderation_request(message.content)
            if response is None or not response.json().get("results", []):
                logger.info(
                    f"Message skipped due to bad response message id: {message.message_id}"
                )
                return None

            moderation_data = response.json().get("results", [])[0]
            CATEGORY_MAP = {
                category.value: category.value.replace("-", "_")
                for category in ModerationCategories
            }

            moderation_response = ModerationResponse.model_validate(moderation_data)
            category_scores = moderation_response.category_scores.dict()

            filtered_scores = ModerationCategoryScores(
                **{
                    cat: category_scores.get(CATEGORY_MAP.get(cat, cat))
                    for cat in categories
                    if category_scores.get(CATEGORY_MAP.get(cat, cat)) is not None
                }
            )
            logger.debug(f"Moderated {message.message_id}")

            return ModeratedMessage(
                message_id=message.message_id,
                content=message.content,
                category_scores=filtered_scores,
                role_idx=message.role_idx,
            )

        except requests.RequestException as e:
            logger.error(f"Failed to moderate messages batch: {str(e)}")
            return None

    def process_conversation(
        self, conv: Conversation, categories: list[str]
    ) -> Conversation:
        """
        Processes and moderates each message in a conversation based on given categories.

        Args:
            conv (Conversation): The conversation to be processed.
            categories (list[str]): The moderation categories to be checked.
            session (requests.Session): The HTTP session used for moderation API requests.

        Returns:
            Conversation: A new Conversation object with moderated messages.
        """
        logger.info(f"Processing conversation {conv.conversation_id}.")
        moderated_messages: list[Message | ModeratedMessage] = []

        for message in conv.messages:
            moderated_message = self.moderate_message(message, categories)
            if moderated_message:
                moderated_messages.append(moderated_message)

        return Conversation(
            conversation_id=conv.conversation_id,
            character_name=conv.character_name,
            messages=moderated_messages,
        )
