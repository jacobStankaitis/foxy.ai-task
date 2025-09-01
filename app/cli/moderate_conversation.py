import os

import ijson
from typing import Generator

import concurrent.futures
from pydantic import ValidationError

from app.logger import setup_logger
from app.schemas.conversation import Conversation
from app.services.openai_api_service import OpenaiApiService

from app.utils.io import efficient_json_writer

logger = setup_logger()
openai_api_service = OpenaiApiService(api_key=os.getenv("OPENAI_API_KEY"))


def load_conversations_streaming(
    input_file: str,
) -> Generator[Conversation, None, None]:
    """
    Loads conversations from a JSON file in a memory-efficient way by streaming the data.

    Args:
        input_file (str): Path to the input file containing conversations in JSON format.

    Yields:
        Generator[Conversation, None, None]: A generator yielding Conversation objects.

    Raises:
        ValidationError: If parsing of a conversation fails due to schema validation issues.
    """
    with open(input_file, "r") as f:
        parser = ijson.items(f, "item")
        for item in parser:
            try:
                yield Conversation(**item)
            except ValidationError as e:
                logger.error(f"Failed to parse conversation: {e}")


def process_conversations(
    input_file: str, categories: list[str], num_threads: int, output_file: str
) -> None:
    """
    Processes conversations from the input file using multiple threads and saves the moderated results to an output file.

    Args:
        input_file (str): Path to the input file containing conversations.
        categories (list[str]): Moderation categories to be checked.
        num_threads (int): Number of threads to use for concurrent processing.
        output_file (str): Path to the output file where moderated conversations will be saved.

    Returns:
        None
    """

    def conversation_generator() -> Generator[Conversation, None, None]:
        """
        Generates moderated conversations using multi-threading.

        Returns:
            Generator[Conversation, None, None]: A generator that yields moderated Conversation objects.
        """
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [
                executor.submit(
                    openai_api_service.process_conversation, conv, categories
                )
                for conv in load_conversations_streaming(input_file)
            ]

            for future in concurrent.futures.as_completed(futures):
                moderated_conv = future.result()
                if moderated_conv:
                    logger.info(
                        f"Conversation processed {moderated_conv.conversation_id}."
                    )
                    yield moderated_conv

    with open(output_file, "w") as f:
        efficient_json_writer(f, conversation_generator())

    logger.info(f"Moderation completed. Results saved to {output_file}.")
