"""Request routes share validation, response parsing, and failure behavior."""

import json

import httpx2
import pytest

from habanero import Crossref, NetworkError, RequestError, ResponseError, TimeoutError
from habanero.request_class import Request
from habanero.request_helpers import build_params


@pytest.fixture(params=["collection", "works", "by_id", "nested_works"])
def route(request):
    def call(cr, **kwargs):
        if request.param == "collection":
            return cr.members(**kwargs)
        if request.param == "works":
            return cr.works(**kwargs)
        if request.param == "by_id":
            return cr.members(ids=98, **kwargs)
        return cr.members(ids=98, works=True, **kwargs)

    return call


@pytest.fixture
def stub():
    clients = []

    def make(outcome):
        calls = []

        def handler(request):
            calls.append(request)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        client = httpx2.Client(transport=httpx2.MockTransport(handler))
        clients.append(client)
        return Crossref(client=client, retries=0), calls

    yield make
    for client in clients:
        client.close()


@pytest.mark.parametrize(
    "message",
    ["invalid query", [{"message": "invalid query", "type": "validation-failure"}]],
)
def test_json_http_errors_are_request_errors(route, stub, message):
    cr, calls = stub(httpx2.Response(400, json={"message": message}))

    with pytest.raises(RequestError) as exc:
        route(cr)

    assert exc.value.status_code == 400
    assert exc.value.error == "invalid query"
    assert isinstance(exc.value.__cause__, httpx2.HTTPStatusError)
    assert len(calls) == 1


def test_agency_json_http_error_is_request_error(stub):
    cr, _ = stub(httpx2.Response(400, json={"message": "invalid DOI"}))
    with pytest.raises(RequestError) as exc:
        cr.registration_agency("10.1/a")
    assert exc.value.status_code == 400
    assert exc.value.error == "invalid DOI"


@pytest.mark.parametrize(
    "body",
    [
        {},
        [],
        None,
        {"message": []},
        {"message": None},
        {"message": [{}]},
        {"message": [None]},
        {"message": {"message": "nested"}},
        {"message": [{"message": 42}]},
    ],
)
def test_unexpected_json_errors_do_not_leak_parser_errors(route, stub, body):
    # content= also covers the JSON null value (json=None means no body in httpx2).
    cr, _ = stub(httpx2.Response(400, content=json.dumps(body)))
    with pytest.raises(RequestError) as exc:
        route(cr)
    assert exc.value.error == "failed to parse error message"


@pytest.mark.parametrize("body", ["not found", '{"message":'])
def test_non_json_http_errors_are_request_errors(route, stub, body):
    cr, _ = stub(httpx2.Response(404, text=body))
    with pytest.raises(RequestError) as exc:
        route(cr)
    assert exc.value.response.status_code == 404
    assert exc.value.error == body
    assert isinstance(exc.value.__cause__, httpx2.HTTPStatusError)


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(400, json={"message": "invalid query"}),
        httpx2.Response(400, json={"message": [{"message": "invalid query"}]}),
        httpx2.Response(400, json={}),
        httpx2.Response(404, text="not found"),
    ],
)
def test_warn_suppresses_json_and_non_json_status_errors(route, stub, response):
    cr, _ = stub(response)
    with pytest.warns(UserWarning, match=str(response.status_code)):
        assert route(cr, warn=True) is None


@pytest.mark.parametrize("warn", [False, True])
@pytest.mark.parametrize("error", [httpx2.ConnectError, httpx2.ReadTimeout])
def test_transport_errors_are_consistent_and_not_suppressed(route, stub, warn, error):
    cause = error("connection failed")
    cr, _ = stub(cause)
    expected = (
        TimeoutError if issubclass(error, httpx2.TimeoutException) else NetworkError
    )
    with pytest.raises(expected, match="https://") as exc:
        route(cr, warn=warn)
    assert exc.value.__cause__ is cause
    assert exc.value.request is cause.request
    assert exc.value.url.startswith("https://")


@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(200, text="not JSON"),
        httpx2.Response(200, content="missing content type"),
    ],
)
def test_successful_non_json_response_raises_response_error(route, stub, response):
    cr, _ = stub(response)
    with pytest.raises(ResponseError) as exc:
        route(cr)
    assert exc.value.status_code == 200


def test_routes_send_the_same_parameters(route, stub):
    body = {"message": {"items": [], "total-results": 0}}
    cr, calls = stub(httpx2.Response(200, json=body))
    select = ["DOI", "title"]

    result = route(
        cr,
        query="ecology",
        filters={"has_full_text": True},
        limit=0,
        offset=0,
        select=select,
        query_container_title="Nature",
        query_author=None,
    )
    assert result == body
    assert dict(calls[0].url.params) == {
        "query": "ecology",
        "filter": "has-full-text:true",
        "rows": "0",
        "offset": "0",
        "select": "DOI,title",
        "query.container-title": "Nature",
    }
    assert select == ["DOI", "title"]


@pytest.mark.parametrize("works", [False, True])
def test_warn_failure_does_not_affect_later_ids(works):
    calls = []
    body = {"message": {"items": [], "total-results": 0}}

    def handler(request):
        calls.append(request)
        if request.url.path.startswith("/members/bad"):
            return httpx2.Response(400, json={"message": "bad ID"})
        return httpx2.Response(200, json=body)

    with httpx2.Client(transport=httpx2.MockTransport(handler)) as client:
        cr = Crossref(client=client)
        with pytest.warns(UserWarning, match="400"):
            result = cr.members(ids=["good", "bad", "good"], works=works, warn=True)
    assert result == [body, None, body]
    assert len(calls) == 3


@pytest.mark.parametrize("nested", [False, True])
def test_json_error_on_later_cursor_page_keeps_earlier_pages(nested):
    page = {
        "message": {
            "items": [{"DOI": "10.1/a"}],
            "total-results": 2,
            "next-cursor": "next",
        }
    }
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx2.Response(200, json=page)
        return httpx2.Response(400, json={"message": "cursor expired"})

    with httpx2.Client(transport=httpx2.MockTransport(handler)) as client:
        cr = Crossref(client=client)
        kwargs = {"cursor": "*", "limit": 1, "warn": True}
        with pytest.warns(UserWarning, match="400"):
            result = (
                cr.members(ids=98, works=True, **kwargs)
                if nested
                else cr.works(**kwargs)
            )
    assert result == [page]
    assert len(calls) == 2


def test_build_params_preserves_zero_and_does_not_mutate_select():
    select = ["DOI", "title"]
    options = {
        "query": "ecology",
        "filters": {"has_full_text": True},
        "offset": 0,
        "limit": 0,
        "select": select,
        "cursor": "*",
        "cursor_max": None,
        "query_container_title": "Nature",
        "query_author": None,
    }
    expected = {
        "query": "ecology",
        "filter": "has-full-text:true",
        "offset": "0",
        "rows": "0",
        "select": "DOI,title",
        "cursor": "*",
        "query.container-title": "Nature",
    }
    assert build_params(**options) == expected
    req = Request(None, None, 30, "https://api.crossref.org", "/works", **options)
    assert req.payload() == expected
    assert req.payload() == expected
    assert req.select is select
    assert select == ["DOI", "title"]


@pytest.mark.parametrize(
    "options, match",
    [
        ({"cursor": 1}, "cursor must"),
        ({"cursor_max": 1.5}, "cursor_max must"),
        ({"cursor_max": ""}, "cursor_max must"),
        ({"cursor_max": 0.0}, "cursor_max must"),
        ({"rows": 1}, "unexpected keyword"),
    ],
)
@pytest.mark.parametrize("kind", ["collection", "works", "nested_works", "by_id"])
def test_validation_matches_before_any_http_call(stub, options, match, kind):
    cr, calls = stub(httpx2.Response(200))
    with pytest.raises(TypeError, match=match):
        if kind == "works":
            cr.works(**options)
        else:
            ids = None if kind == "collection" else 98
            cr.members(ids=ids, works=kind == "nested_works", **options)
    assert calls == []
