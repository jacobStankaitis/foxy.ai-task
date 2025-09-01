from typing import Generator, Any

from pydantic import ValidationError

from app.logger import setup_logger
from app.schemas.conversation import Conversation, Message

logger = setup_logger()


def read_file_line_by_line(input_file: str) -> Generator[str, None, None]:
    """Read the file line by line and yield each line."""
    try:
        with open(input_file, encoding="utf-8") as file:
            for line in file:
                yield line.strip()
    except Exception as e:
        logger.error(f"Error reading input file: {e}")
        raise e


def process_conversation_block(lines: list[str]) -> Conversation | bool:
    """Process a single conversation block and return a validated Conversation."""
    messages = []
    character_name = None
    for i, line in enumerate(lines):
        if ":" not in line:
            logger.info(
                f"Expected line to have ':' character, but not found which may result in message loss."
                f" Line: {i}"
            )
            continue

        speaker, content = parse_message(line)
        role_index = determine_role_index(speaker)

        if role_index == 1:
            character_name = speaker

        message = create_message(role_index, content)
        messages.append(message)

    if not character_name:
        logger.error("Character name not found in conversation block")
        return False

    return validate_conversation(character_name, messages)


def parse_message(line: str) -> tuple[str, str]:
    """Parse a single line to extract the speaker and content."""
    speaker, content = line.split(":", 1)
    speaker = speaker.strip().title()  # Convert speaker name to title case
    content = content.strip()
    return speaker, content


def determine_role_index(speaker: str) -> int:
    """Determine the role index based on the speaker."""
    return 1 if speaker != "User" else 0


def create_message(role_index: int, content: str) -> Message:
    """Create a new Message object."""
    return Message(role_idx=role_index, content=content)


def validate_conversation(
    character_name: str, messages: list[Message]
) -> Conversation | bool:
    """Validate and return a Conversation object."""
    try:
        return Conversation(character_name=character_name, messages=messages)
    except ValidationError as e:
        logger.error(f"Validation error in conversation: {e}")
        return False


def parse_conversation_file(input_file: str) -> Generator[Conversation, None, None]:
    """
    Parses the conversation file line by line and yields Conversation models.
    This method is memory-efficient for large files.
    """
    lines: list[str] = []
    for line in read_file_line_by_line(input_file):
        if line == "":
            # End of conversation block
            if lines:
                conversation: Any = process_conversation_block(lines)
                if conversation:
                    yield conversation
                lines = []  # Reset for the next conversation
        else:
            lines.append(line)

    # Handle the last conversation block if file doesn't end with a blank line
    if lines:
        conversation = process_conversation_block(lines)
        if conversation:
            yield conversation
