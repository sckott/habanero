"""Shared parameter validation and HTTP handling for Crossref requests."""

import warnings

import httpx2
from urllib3.exceptions import ConnectTimeoutError

from .exceptions import RequestError
from .facets import validate_facets
from .field_queries import validate_field_queries
from .filterhandler import filter_handler
from .habanero_utils import (
    check_filter_kwarg,
    check_json,
    check_unknown_kwargs,
    filter_dict,
    ifelsestr,
    is_json,
    make_ua,
    parse_json_err,
    rename_query_filters,
)
from .select import validate_select
from .sort import validate_sort


def build_params(
    query=None,
    filters=None,
    offset=None,
    limit=None,
    sample=None,
    sort=None,
    order=None,
    facet=None,
    select=None,
    cursor=None,
    cursor_max=5000,
    **kwargs,
):
    """Validate request options and return Crossref query parameters."""
    check_filter_kwarg(kwargs)
    check_unknown_kwargs(kwargs)
    if not isinstance(cursor, (type(None), str)):
        raise TypeError("cursor must be of class str")
    if not isinstance(cursor_max, (type(None), int)):
        raise TypeError("cursor_max must be of class int (or None for no cap)")

    filt = filter_handler(filters)
    if isinstance(select, list):
        select = ",".join(select)

    validate_facets(facet)
    validate_sort(sort)
    validate_select(select)
    field_queries = filter_dict(kwargs)
    fq_keys = [
        k.replace("query_", "query.", 1).replace("_", "-") for k in field_queries
    ]
    validate_field_queries(fq_keys if fq_keys else None)

    payload = {
        "query": query,
        "filter": filt,
        # Keep zero values: rows=0 requests counts, offset=0 is valid.
        "offset": ifelsestr(offset),
        "rows": ifelsestr(limit),
        "sample": sample,
        "sort": sort,
        "order": order,
        "facet": facet,
        "select": select,
        "cursor": cursor,
    }
    payload = {k: v for k, v in payload.items() if v}
    payload.update(field_queries)
    return rename_query_filters(payload)


def _get(
    url,
    params,
    *,
    client,
    mailto=None,
    ua_string=None,
    timeout=None,
    should_warn=False,
    warning_id=None,
):
    """Fetch JSON, using the same error policy for every Crossref endpoint.

    JSON HTTP errors become RequestError; non-JSON errors retain HTTPStatusError.
    With should_warn, either HTTP status failure warns and returns None instead.
    Transport failures are not suppressed.
    """
    try:
        response = client.get(
            url, params=params, headers=make_ua(mailto, ua_string), timeout=timeout
        )
        response.raise_for_status()
    except httpx2.HTTPStatusError as exc:
        response = exc.response
        if should_warn:
            label = f" on {warning_id}" if warning_id is not None else ""
            warnings.warn(
                f"{response.status_code}{label}: {response.reason_phrase}",
                stacklevel=3,
            )
            return None
        if is_json(response):
            raise RequestError(response.status_code, parse_json_err(response)) from exc
        raise
    except ConnectTimeoutError as exc:
        raise httpx2.ConnectTimeout(str(exc)) from exc
    except httpx2.HTTPError as exc:
        raise RuntimeError(f"HTTP Exception for {url} - {exc}") from exc

    check_json(response)
    return response.json()
