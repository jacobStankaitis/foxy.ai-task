from typing import Optional

import requests


def is_rate_limit_error(exception: BaseException) -> bool:
    """
    Determines if the given exception is caused by an HTTP rate-limiting error (HTTP 429).

    Args:
        exception (BaseException): The exception to inspect.

    Returns:
        bool: True if the exception is due to rate-limiting (HTTP 429), False otherwise.
    """
    if isinstance(exception, requests.exceptions.RequestException):
        response: Optional[requests.Response] = getattr(exception, "response", None)
        return response is not None and response.status_code == 429
    return False
