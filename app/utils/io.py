import json
from typing import Generator, IO

from app.schemas.conversation import Conversation


def efficient_json_writer(
    f: IO[str], conversations: Generator[Conversation, None, None]
) -> None:
    """
    Write conversations to the output file in an efficient, memory-conscious way.
    Accepts a generator of Conversation models and writes them incrementally.

    Args:
        f (IO): A file-like object where the conversations will be written as JSON.
        conversations (Generator[Conversation, None, None]): A generator of Conversation objects.

    Returns:
        None
    """
    f.write("[")

    first = True
    for conversation in conversations:

        if not first:
            f.write(",")

        json.dump(
            conversation.model_dump(exclude_none=True, exclude_unset=True),
            f,
            ensure_ascii=False,
            indent=4,
        )
        first = False

    f.write("]")
