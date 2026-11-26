"""Public error policy across JSON, XML and citation-text entry points."""

import builtins
import json
import pickle
import warnings
from types import SimpleNamespace
from xml.parsers.expat import ExpatError

import httpx2
import pytest

import habanero
from habanero.http import get_response

JSON_ROUTES = [
    "collection",
    "works",
    "by_id",
    "nested_works",
    "agency",
    "random_dois",
    "styles_commit",
    "styles_tree",
]
HTTP_ROUTES = [*JSON_ROUTES, "counts", "content"]
WARN_ROUTES = ["collection", "works", "by_id", "nested_works", "content_batch"]


@pytest.fixture
def calls():
    return []


@pytest.fixture
def invoke(monkeypatch, calls):
    clients = []

    def call(route, outcome, *, warn=False):
        def handler(request):
            calls.append(request)
            if route == "styles_tree" and len(calls) == 1:
                return httpx2.Response(200, json=[{"sha": "abc"}])
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        client = httpx2.Client(transport=httpx2.MockTransport(handler))
        clients.append(client)
        monkeypatch.setattr(httpx2, "get", client.get)
        cr = habanero.Crossref(client=client, retries=0)
        if route == "collection":
            return cr.members(warn=warn)
        if route == "works":
            return cr.works(warn=warn)
        if route == "by_id":
            return cr.works(ids="10.1/a", warn=warn)
        if route == "nested_works":
            return cr.members(ids=98, works=True, warn=warn)
        if route == "agency":
            return cr.registration_agency("10.1/a")
        if route == "random_dois":
            return cr.random_dois()
        if route.startswith("styles_"):
            return habanero.csl_styles()
        if route == "counts":
            return habanero.citation_count("10.1/a", email="test@example.com")
        if route == "content_batch":
            return habanero.content_negotiation(["10.1/a", "10.1/b"])
        assert route == "content"
        return habanero.content_negotiation("10.1/a")

    yield call
    for client in clients:
        client.close()


@pytest.mark.parametrize("route", HTTP_ROUTES)
@pytest.mark.parametrize("status", [302, 404, 429, 503])
@pytest.mark.parametrize(
    "body",
    [
        '{"message":"bad request"}',
        '{"message":[{"message":"bad request"}]}',
        "not found",
        "<html>upstream failed</html>",
        '{"message":',
        "",
        "null",
    ],
)
def test_status_errors_do_not_depend_on_body(invoke, route, status, body):
    response = httpx2.Response(status, content=body)
    with pytest.raises(habanero.RequestError) as caught:
        invoke(route, response)
    error = caught.value
    assert isinstance(error, habanero.Error)
    assert error.status_code == status
    assert error.response is response
    assert error.args == (status, error.error)
    assert str(error) == f'({status}) caused by "{error.error}"'
    assert isinstance(error.__cause__, httpx2.HTTPStatusError)
    assert error.__cause__.response is response


@pytest.mark.parametrize("route", [*HTTP_ROUTES, "content_batch"])
@pytest.mark.parametrize(
    "error_type, expected",
    [
        (httpx2.ConnectTimeout, habanero.TimeoutError),
        (httpx2.ReadTimeout, habanero.TimeoutError),
        (httpx2.WriteTimeout, habanero.TimeoutError),
        (httpx2.PoolTimeout, habanero.TimeoutError),
        (httpx2.ConnectError, habanero.NetworkError),
        (httpx2.ReadError, habanero.NetworkError),
        (httpx2.RemoteProtocolError, habanero.NetworkError),
        (httpx2.LocalProtocolError, habanero.NetworkError),
        (httpx2.ProxyError, habanero.NetworkError),
        (httpx2.UnsupportedProtocol, habanero.NetworkError),
        (httpx2.TooManyRedirects, habanero.NetworkError),
        (httpx2.DecodingError, habanero.ResponseError),
    ],
)
def test_request_failures_keep_type_and_cause(invoke, route, error_type, expected):
    cause = error_type("failed")
    with pytest.raises(expected) as caught:
        invoke(route, cause, warn=True)
    error = caught.value
    assert type(error) is expected
    assert error.__cause__ is cause
    assert error.request is cause.request
    assert error.url == str(cause.request.url)
    if expected is habanero.ResponseError:
        assert error.response is None
        assert error.status_code is None
    else:
        assert not hasattr(error, "status_code")


@pytest.mark.parametrize("route", WARN_ROUTES)
@pytest.mark.parametrize("body", ['{"message":"bad request"}', "not found", ""])
def test_warning_modes_suppress_only_status_failures(invoke, route, body):
    with pytest.warns(UserWarning, match="404"):
        result = invoke(route, httpx2.Response(404, content=body), warn=True)
    assert result == ([None, None] if route == "content_batch" else None)


@pytest.mark.parametrize("route", JSON_ROUTES)
@pytest.mark.parametrize(
    "response",
    [
        httpx2.Response(200, text="Not implemented."),
        httpx2.Response(200, content=b"{}"),
        httpx2.Response(
            200, content=b'{"message":', headers={"Content-Type": "application/json"}
        ),
    ],
)
def test_invalid_json_responses_are_response_errors(invoke, route, response):
    with pytest.raises(habanero.ResponseError) as caught:
        invoke(route, response, warn=True)
    assert caught.value.response is response
    assert caught.value.status_code == 200
    if response.headers.get("Content-Type") == "application/json":
        assert isinstance(caught.value.__cause__, json.JSONDecodeError)


@pytest.mark.parametrize("route", JSON_ROUTES)
@pytest.mark.parametrize("body", [None, [], {}, {"message": None}])
def test_missing_required_response_structure(invoke, route, body):
    response = httpx2.Response(
        200, content=json.dumps(body), headers={"Content-Type": "application/json"}
    )
    with pytest.raises(habanero.ResponseError) as caught:
        invoke(route, response)
    assert caught.value.response is response


@pytest.mark.parametrize(
    "route, body",
    [
        ("works", {"message": {"items": []}}),
        ("works", {"message": {"items": None, "total-results": 0}}),
        ("works", {"message": {"items": [], "total-results": "0"}}),
        ("works", {"message": {"items": [], "total-results": True}}),
        ("works", {"message": {"items": [], "total-results": -1}}),
        (
            "works",
            {"message": {"items": [], "total-results": 0, "next-cursor": 1}},
        ),
        ("agency", {"message": {"agency": {}}}),
        ("agency", {"message": {"agency": {"label": None}}}),
        ("random_dois", {"message": {"items": [{}]}}),
        ("random_dois", {"message": {"items": [None]}}),
        ("styles_commit", []),
        ("styles_commit", [{"sha": None}]),
        ("styles_commit", [{"sha": ""}]),
        ("styles_tree", {"tree": [{}]}),
        ("styles_tree", {"tree": [None]}),
        ("styles_tree", {"tree": None}),
    ],
)
def test_invalid_fields_consumed_locally(invoke, route, body):
    with pytest.raises(habanero.ResponseError):
        invoke(route, httpx2.Response(200, json=body))


@pytest.mark.parametrize(
    "body, cause",
    [
        ("<broken", ExpatError),
        ('<?xml version="1.0" encoding="not-a-real-encoding"?><root/>', LookupError),
        ('<root><crm-item name="citedby-count">bad</crm-item></root>', ValueError),
        ('<root><crm-item name="citedby-count"/></root>', ValueError),
    ],
)
def test_invalid_citation_count(invoke, body, cause):
    response = httpx2.Response(200, text=body)
    with pytest.raises(habanero.ResponseError) as caught:
        invoke("counts", response)
    assert caught.value.response is response
    assert isinstance(caught.value.__cause__, cause)


def test_valid_missing_citation_count_keeps_value_error(invoke):
    with pytest.raises(ValueError, match="citedby-count not found"):
        invoke("counts", httpx2.Response(200, text="<root/>"))


@pytest.mark.parametrize(
    "content_type", ["Application/JSON", "application/problem+json"]
)
def test_json_media_types(invoke, content_type):
    response = httpx2.Response(
        200,
        content='{"message":{}}',
        headers={"Content-Type": content_type + "; charset=utf-8"},
    )
    assert invoke("by_id", response) == {"message": {}}


def test_exception_hierarchy_and_legacy_constructor():
    error = habanero.RequestError(404, "not found")
    assert error.response is None
    assert error.args == (404, "not found")
    assert str(error) == '(404) caused by "not found"'
    assert isinstance(habanero.TimeoutError("slow"), habanero.NetworkError)
    assert not isinstance(habanero.TimeoutError("slow"), builtins.TimeoutError)
    assert isinstance(habanero.IncompatibleParameterError("bad"), habanero.Error)
    assert isinstance(habanero.IncompatibleParameterError("bad"), TypeError)


@pytest.mark.parametrize(
    "error",
    [
        habanero.RequestError(404, "not found"),
        habanero.NetworkError("failed", url="https://example.com"),
        habanero.TimeoutError("slow", url="https://example.com"),
        habanero.ResponseError("invalid", response=httpx2.Response(200)),
    ],
)
def test_exception_pickle_round_trip(error):
    restored = pickle.loads(pickle.dumps(error))
    assert type(restored) is type(error)
    assert restored.args == error.args
    assert str(restored) == str(error)


def test_custom_client_timeout_without_request():
    cause = httpx2.ConnectTimeout("slow")

    def get(*args, **kwargs):
        raise cause

    with pytest.raises(habanero.TimeoutError) as caught:
        get_response("https://example.com", client=SimpleNamespace(get=get))
    assert caught.value.__cause__ is cause
    assert caught.value.request is None
    assert caught.value.url == "https://example.com"


@pytest.mark.parametrize(
    "error", [httpx2.InvalidURL("bad URL"), TypeError("bad argument"), KeyError("bug")]
)
def test_programming_and_argument_errors_are_not_wrapped(invoke, error):
    with pytest.raises(type(error)) as caught:
        invoke("by_id", error)
    assert caught.value is error


def test_multi_id_content_negotiation_keeps_successes(monkeypatch):
    def handler(request):
        if request.url.path.endswith("/bad"):
            return httpx2.Response(404, text="not found")
        return httpx2.Response(200, text="citation")

    with httpx2.Client(transport=httpx2.MockTransport(handler)) as client:
        monkeypatch.setattr(httpx2, "get", client.get)
        with pytest.warns(UserWarning, match="404"):
            result = habanero.content_negotiation(
                ["good", "bad", "good"], citation_format="text"
            )
    assert result == ["citation", None, "citation"]


def test_response_validation_is_not_a_warning(invoke):
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        with pytest.raises(habanero.ResponseError):
            invoke("works", httpx2.Response(200, json={}), warn=True)
    assert recorded == []


def test_invalid_content_encoding_is_a_response_error(invoke):
    response = httpx2.Response(
        200,
        stream=httpx2.ByteStream(b"not gzip data"),
        headers={"Content-Encoding": "gzip"},
    )
    with pytest.raises(habanero.ResponseError) as caught:
        invoke("by_id", response)
    assert isinstance(caught.value.__cause__, httpx2.DecodingError)
    assert caught.value.url.endswith("/works/10.1/a")


def test_valid_styles_tree(invoke, calls):
    assert invoke(
        "styles_tree",
        httpx2.Response(
            200, json={"tree": [{"path": "apa.csl"}, {"path": "README.md"}]}
        ),
    ) == ["apa"]
    assert len(calls) == 2
    assert calls[1].url.path.endswith("/git/trees/abc")


@pytest.mark.parametrize("nested", [False, True])
@pytest.mark.parametrize(
    "outcome, expected",
    [
        (httpx2.Response(200, json={"message": {}}), habanero.ResponseError),
        (httpx2.ReadTimeout("slow"), habanero.TimeoutError),
    ],
)
def test_later_page_non_status_failures_are_not_suppressed(nested, outcome, expected):
    calls = []
    page = {
        "message": {
            "items": [{"DOI": "10.1/a"}],
            "total-results": 2,
            "next-cursor": "next",
        }
    }

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx2.Response(200, json=page)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    with httpx2.Client(transport=httpx2.MockTransport(handler)) as client:
        cr = habanero.Crossref(client=client, retries=0)
        with pytest.raises(expected):
            if nested:
                cr.members(ids=98, works=True, cursor="*", warn=True)
            else:
                cr.works(cursor="*", warn=True)
    assert len(calls) == 2
