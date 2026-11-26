"""Shared parameter validation and HTTP handling for Crossref requests."""

from .exceptions import ResponseError
from .facets import validate_facets
from .field_queries import validate_field_queries
from .filterhandler import filter_handler
from .habanero_utils import (
    check_filter_kwarg,
    check_unknown_kwargs,
    filter_dict,
    ifelsestr,
    make_ua,
    rename_query_filters,
)
from .http import get_response, response_json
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
    validator=None,
):
    """Fetch a Crossref message, optionally validating fields consumed locally."""
    response = get_response(
        url,
        client=client,
        params=params,
        headers=make_ua(mailto, ua_string),
        timeout=timeout,
        should_warn=should_warn,
        warning_id=warning_id,
        warning_stacklevel=4,
    )
    if response is None:
        return None
    data = response_json(response)
    if not isinstance(data, dict) or not isinstance(data.get("message"), dict):
        raise ResponseError("Expected a Crossref message object", response=response)
    if validator is not None:
        validator(data["message"], response)
    return data


def validate_work_list(message, response):
    """Validate only fields required by local pagination and query consumers."""
    total = message.get("total-results")
    cursor = message.get("next-cursor")
    if (
        not isinstance(message.get("items"), list)
        or isinstance(total, bool)
        or not isinstance(total, int)
        or total < 0
        or (cursor is not None and not isinstance(cursor, str))
    ):
        raise ResponseError("Invalid Crossref works list", response=response)


def validate_agency(message, response):
    agency = message.get("agency")
    if not isinstance(agency, dict) or not isinstance(agency.get("label"), str):
        raise ResponseError("Missing registration agency label", response=response)


def validate_dois(message, response):
    items = message.get("items")
    if not isinstance(items, list) or not all(
        isinstance(item, dict) and isinstance(item.get("DOI"), str) for item in items
    ):
        raise ResponseError("Expected a list of DOI records", response=response)
