"""Return types depend on the type of `ids` (and on `cursor`), never on counts.

Uses a mock transport, so no network is needed.
"""

import httpx2
import pytest

from habanero import Crossref, WorksQuery


def _stub(*, next_cursor=None):
    calls = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request.url.path)
        if request.url.path.endswith("/agency"):
            body = {
                "status": "ok",
                "message-type": "work-agency",
                "message": {"agency": {"label": "Crossref"}},
            }
        elif request.url.path.endswith("/works") or request.url.path == "/works":
            body = {
                "status": "ok",
                "message-type": "work-list",
                "message": {
                    "items": [{"DOI": "10.1/a"}],
                    "total-results": 1,
                    "next-cursor": next_cursor,
                },
            }
        else:
            body = {
                "status": "ok",
                "message-type": "work",
                "message": {"DOI": request.url.path},
            }
        return httpx2.Response(200, json=body)

    client = httpx2.Client(transport=httpx2.MockTransport(handler))
    return Crossref(client=client), calls


@pytest.mark.parametrize("method", ["works", "members", "funders", "journals"])
def test_single_str_id_returns_dict(method):
    cr, _ = _stub()
    assert isinstance(getattr(cr, method)(ids="a"), dict)


def test_prefixes_single_str_id_returns_dict():
    cr, _ = _stub()
    assert isinstance(cr.prefixes("10.1016"), dict)


def test_single_int_id_returns_dict():
    cr, _ = _stub()
    assert isinstance(cr.members(ids=98), dict)


@pytest.mark.parametrize("method", ["works", "members", "funders", "journals"])
@pytest.mark.parametrize("n", [1, 2, 3])
def test_list_of_ids_returns_list_of_same_length(method, n):
    cr, _ = _stub()
    res = getattr(cr, method)(ids=[f"id{i}" for i in range(n)])
    assert isinstance(res, list)
    assert len(res) == n
    assert all(isinstance(r, dict) for r in res)


def test_list_of_ids_with_works_returns_list_even_for_one():
    cr, _ = _stub()
    res = cr.members(ids=[98], works=True)
    assert isinstance(res, list)
    assert len(res) == 1
    assert isinstance(res[0], dict)


def test_single_id_with_works_returns_dict():
    cr, _ = _stub()
    assert isinstance(cr.members(ids=98, works=True), dict)


def test_string_ids_are_not_split_on_whitespace():
    cr, calls = _stub()
    res = cr.works(ids="10.1/a b")
    assert isinstance(res, dict)
    assert len(calls) == 1


def test_registration_agency_follows_ids_type():
    cr, _ = _stub()
    assert cr.registration_agency("10.1/a") == "Crossref"
    assert cr.registration_agency(["10.1/a"]) == ["Crossref"]
    assert cr.registration_agency(["10.1/a", "10.1/b"]) == ["Crossref", "Crossref"]


def test_no_ids_no_cursor_returns_dict():
    cr, _ = _stub()
    assert isinstance(cr.works(query="x"), dict)


@pytest.mark.parametrize("next_cursor", [None, "c1"])
def test_cursor_always_returns_list_of_pages(next_cursor):
    # the single page returned already satisfies cursor_max, or has no next cursor
    cr, _ = _stub(next_cursor=next_cursor)
    res = cr.works(query="x", cursor="*", cursor_max=1)
    assert isinstance(res, list)
    assert len(res) == 1
    assert isinstance(res[0], dict)


def test_cursor_with_ids_route_returns_list_of_pages():
    cr, _ = _stub()
    res = cr.members(ids=98, works=True, cursor="*", cursor_max=10)
    assert isinstance(res, list)
    assert len(res) == 1


def test_worksquery_iterates_over_list_of_ids_results():
    cr, _ = _stub()
    query = WorksQuery(cr).members(ids=[1, 2])
    assert [w["DOI"] for w in query] == ["10.1/a", "10.1/a"]
