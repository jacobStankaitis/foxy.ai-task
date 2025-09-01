from typing import Generator
import click
from app.schemas.conversation import Conversation
from app.schemas.moderation import ModerationCategories
from app.utils.io import efficient_json_writer
from app.cli.moderate_conversation import process_conversations
from app.cli.structure_conversations import parse_conversation_file
from app.logger import setup_logger, get_logger_numeric_level

logger = setup_logger()


@click.group()
@click.option(
    "--log",
    default="INFO",
    help="Set the logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL",
)
def cli(log: str) -> None:
    """Entry point for CLI"""
    numeric_level = get_logger_numeric_level(log)
    logger.setLevel(numeric_level)


@cli.command()
@click.option(
    "--input-file", type=click.Path(exists=True, dir_okay=False), required=True
)
@click.option(
    "--output-file",
    type=click.Path(
        dir_okay=False,
        writable=True,
    ),
    required=True,
)
def structure_conversations(input_file: str, output_file: str) -> None:
    """
    Converts a plain text conversation file to a structured JSON format.
    """
    try:
        logger.debug(f"Opening {input_file} to fetch conversations")
        logger.info("Starting to fetch conversations")

        conversations: Generator[Conversation, None, None] = parse_conversation_file(
            input_file
        )

        logger.info(f"Writing conversations to file {output_file}")
        with open(output_file, "w", encoding="utf-8") as f:
            efficient_json_writer(f, conversations)

        logger.info(f"Converted conversations written to {output_file}")

    except Exception as e:
        logger.error(f"Failed to convert conversations: {e}")


@cli.command()
@click.option(
    "--input-file", type=click.Path(exists=True, dir_okay=False), required=True
)
@click.option(
    "--output-file",
    type=click.Path(
        dir_okay=False,
        writable=True,
    ),
    required=True,
)
@click.option(
    "--categories",
    type=click.Choice([e.value for e in ModerationCategories]),
    multiple=True,
    required=True,
)
@click.option("--num-threads", type=click.IntRange(min=1), default=10)
def moderate_structured_conversations(
    input_file: str, output_file: str, categories: list[str], num_threads: int
) -> None:
    """
    Moderates structured conversation file using OpenAI moderation API.
    """
    try:
        process_conversations(input_file, categories, num_threads, output_file)

    except Exception as e:
        logger.error(f"Failed to process conversations: {str(e)}", exc_info=True)


if __name__ == "__main__":
    cli()
