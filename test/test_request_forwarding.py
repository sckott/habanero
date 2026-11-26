from unittest.mock import patch

import pytest

from habanero import Crossref
from habanero.request_helpers import validate_dois


@pytest.mark.parametrize(
    "method", ["works", "members", "prefixes", "funders", "journals", "types"]
)
def test_request_options_are_forwarded_by_keyword(method):
    options = {
        "ids": "example-id",
        "query": "ecology",
        "filters": {"type": "journal-article"},
        "offset": 0,
        "limit": 7,
        "sample": 3,
        "sort": "published",
        "order": "asc",
        "facet": "type-name:*",
        "select": ["DOI", "title"],
        "works": True,
        "cursor": "*",
        "cursor_max": 123,
        "progress_bar": True,
        "warn": True,
        "query_author": "Smith",
    }
    if method == "works":
        del options["works"]
    elif method == "prefixes":
        del options["query"]

    expected = {**options, "should_warn": options["warn"]}
    del expected["warn"]
    if method == "works":
        # By-ID works requests intentionally do not forward cursor options.
        expected.update(works=None, cursor=None, cursor_max=None)
    if method == "prefixes":
        expected["query"] = None
    else:
        expected["agency"] = None

    with (
        Crossref() as cr,
        patch("habanero.crossref.crossref.request", autospec=True) as request,
    ):
        response = getattr(cr, method)(**options)

        request.assert_called_once_with(cr, f"/{method}/", **expected)
        assert response is request.return_value


@pytest.mark.parametrize("method", ["licenses", "registration_agency", "random_dois"])
def test_special_request_options_are_forwarded_by_keyword(method):
    expected = dict.fromkeys(
        [
            "ids",
            "query",
            "filters",
            "offset",
            "limit",
            "sample",
            "sort",
            "order",
            "facet",
            "select",
            "works",
            "cursor",
            "cursor_max",
        ]
    )
    if method == "licenses":
        options = {
            "query": "creative",
            "offset": 0,
            "limit": 7,
            "sort": "relevance",
            "order": "asc",
            "facet": True,
        }
        expected.update(options)
        path = "/licenses/"
        payload = {"message": {"items": []}}
        result = payload
    elif method == "registration_agency":
        options = {"ids": "10.1234/example"}
        expected.update(ids=options["ids"], agency=True)
        path = "/works/"
        payload = {"message": {"agency": {"label": "Crossref"}}}
        result = ["Crossref"]
    else:
        options = {"sample": 3}
        expected.update(
            sample=3, works=True, agency=None, response_validator=validate_dois
        )
        path = "/works/"
        payload = {"message": {"items": [{"DOI": "10.1234/example"}]}}
        result = ["10.1234/example"]

    options["query_author"] = "Smith"
    expected["query_author"] = "Smith"

    with (
        Crossref() as cr,
        patch(
            "habanero.crossref.crossref.request", autospec=True, return_value=payload
        ) as request,
    ):
        response = getattr(cr, method)(**options)

        request.assert_called_once_with(cr, path, **expected)
        assert response == result
