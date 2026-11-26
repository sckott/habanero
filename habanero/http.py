"""Shared HTTP failure policy, independent of endpoint response formats.

Retrying clients belong below this boundary: only the final failure is
translated. Callers decide which HTTP status failures may become warnings.
"""

import warnings

import httpx2

from .exceptions import NetworkError, RequestError, ResponseError, TimeoutError
from .habanero_utils import check_json, parse_json_err


def get_response(
    url,
    *,
    client=None,
    should_warn=False,
    warning_id=None,
    warning_stacklevel=3,
    **kwargs,
):
    """Return a successful response, or None for a suppressed HTTP status error.

    Invalid arguments/URLs and unrelated programming errors are not translated.
    Transport, redirect and decoding failures are never suppressed.
    """
    client = httpx2 if client is None else client
    try:
        response = client.get(url, **kwargs)
        response.raise_for_status()
    except httpx2.HTTPStatusError as exc:
        response = exc.response
        if should_warn:
            label = f" on {warning_id}" if warning_id is not None else ""
            warnings.warn(
                f"{response.status_code}{label}: {response.reason_phrase}",
                stacklevel=warning_stacklevel,
            )
            return None
        raise RequestError(
            response.status_code, parse_json_err(response), response=response
        ) from exc
    except httpx2.RequestError as exc:
        try:
            request = exc.request
        except RuntimeError:
            # Custom clients can raise an error without an attached request.
            request = None
        if isinstance(exc, httpx2.TimeoutException):
            error_type = TimeoutError
        elif isinstance(exc, httpx2.DecodingError):
            error_type = ResponseError
        else:
            error_type = NetworkError
        raise error_type(
            f"Request failed for {url} - {exc}", request=request, url=url
        ) from exc
    return response


def response_json(response):
    """Decode an expected JSON response without leaking JSON parser errors."""
    check_json(response)
    try:
        return response.json()
    except ValueError as exc:
        raise ResponseError("Invalid JSON response", response=response) from exc
