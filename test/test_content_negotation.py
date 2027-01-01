import re
import warnings
from typing import no_type_check
from unittest.mock import patch

import httpx2
import pytest
from httpx2 import HTTPError

from habanero import cn

bibtex = "@article{Frank_1970,\n\tdoi = {10.1126/science.169.3946.635},\n\turl = {http://dx.doi.org/10.1126/science.169.3946.635},\n\tyear = 1970,\n\tmonth = {aug},\n\tpublisher = {American Association for the Advancement of Science ({AAAS})},\n\tvolume = {169},\n\tnumber = {3946},\n\tpages = {635--641},\n\tauthor = {H. S. Frank},\n\ttitle = {The Structure of Ordinary Water: New data and interpretations are yielding new insights into this fascinating substance},\n\tjournal = {Science}\n}"
cjson = '{"indexed":{"date-parts":[[2015,9,18]],"date-time":"2015-09-18T16:11:22Z","timestamp":1442592682239},"reference-count":0,"publisher":"American Association for the Advancement of Science (AAAS)","issue":"3946","DOI":"10.1126\\/science.169.3946.635","type":"journal-article","created":{"date-parts":[[2006,10,5]],"date-time":"2006-10-05T12:56:56Z","timestamp":1160053016000},"page":"635-641","source":"CrossRef","title":"The Structure of Ordinary Water: New data and interpretations are yielding new insights into this fascinating substance","prefix":"http:\\/\\/id.crossref.org\\/prefix\\/10.1126","volume":"169","author":[{"affiliation":[],"family":"Frank","given":"H. S."}],"member":"http:\\/\\/id.crossref.org\\/member\\/221","container-title":"Science","deposited":{"date-parts":[[2011,6,27]],"date-time":"2011-06-27T21:18:25Z","timestamp":1309209505000},"score":1.0,"subtitle":[],"issued":{"date-parts":[[1970,8,14]]},"URL":"http:\\/\\/dx.doi.org\\/10.1126\\/science.169.3946.635","ISSN":["0036-8075","1095-9203"]}'


@pytest.mark.vcr
def test_content_negotiation():
    """content negotiation - default - bibtex"""
    res = cn.content_negotiation(ids="10.1126/science.169.3946.635")
    assert isinstance(res, str)


def pkgverBounds(pkg, minVer, maxVer=None):
    from importlib.metadata import version
    from importlib.util import find_spec

    from packaging.version import Version

    # Package not installed
    if not find_spec(pkg):
        return False

    ver = Version(version(pkg))

    return Version(minVer) <= ver and (maxVer is None or ver < Version(maxVer))


# addresses https://github.com/sckott/habanero/issues/144
# this DOI gives back the month as "sep" instead of "{sep}" as it should
@pytest.mark.vcr
@pytest.mark.skipif(
    not pkgverBounds("bibtexparser", "2.0.0b5"),
    reason='Test requires the optional dependency "bibtexparser" to run',
)
def test_content_negotiation_bad_bibtex():
    """content negotiation - bad bibtex is fixed correctly"""
    month_regex = re.compile(r"\{Sept\}")
    res = cn.content_negotiation(ids="10.1139/cjc-2022-0282")
    assert isinstance(res, str)
    assert month_regex.search(res) is not None


@pytest.mark.vcr
def test_content_negotiation_with_unicode_doi():
    """content negotiation - unicode"""
    res = cn.content_negotiation(ids="10.1126/science.169.3946.635")
    assert isinstance(res, str)


@pytest.mark.vcr
def test_content_negotiation_citeproc_json():
    """content negotiation - citeproc-json"""
    res = cn.content_negotiation(
        ids="10.1126/science.169.3946.635", citation_format="citeproc-json"
    )
    assert isinstance(res, str)


@pytest.mark.vcr
def test_content_negotiation_alt_url():
    """content negotiation - alternative url"""
    res = cn.content_negotiation(
        ids="10.1126/science.169.3946.635", url="http://doi.org"
    )
    assert isinstance(res, str)


@pytest.mark.vcr
def test_content_negotiation_style():
    """content negotiation - style"""
    res_apa = cn.content_negotiation(
        ids="10.1126/science.169.3946.635", citation_format="text", style="apa"
    )
    res_ieee = cn.content_negotiation(
        ids="10.1126/science.169.3946.635", citation_format="text", style="ieee"
    )
    assert res_apa != res_ieee


def _fake_get(url, **kwargs):
    return httpx2.Response(200, text=f"cite:{url}", request=httpx2.Request("GET", url))


def test_content_negotiation_str_id_returns_str():
    with patch("habanero.cnrequest.httpx2.get", side_effect=_fake_get):
        res = cn.content_negotiation(ids="10.1/a")
    assert isinstance(res, str)


def test_content_negotiation_str_id_is_not_split_on_whitespace():
    with patch("habanero.cnrequest.httpx2.get", side_effect=_fake_get) as get:
        res = cn.content_negotiation(ids="10.1/a b")
    assert isinstance(res, str)
    assert get.call_count == 1


@pytest.mark.parametrize("n", [1, 2, 3])
def test_content_negotiation_list_returns_list_of_same_length(n):
    ids = [f"10.1/{i}" for i in range(n)]
    with patch("habanero.cnrequest.httpx2.get", side_effect=_fake_get):
        res = cn.content_negotiation(ids=ids)
    assert isinstance(res, list)
    assert len(res) == n
    assert all(isinstance(r, str) for r in res)


@pytest.fixture
def cn_get():
    with patch("habanero.cnrequest.httpx2.get") as get:
        yield get


def test_content_negotiation_continues_after_read_timeout(cn_get):
    ids = ["10.5167/UZH-30455", "10.5167/UZH-49216", "10.5167/UZH-503"]
    cn_get.side_effect = [
        httpx2.Response(200, text="first"),
        httpx2.ReadTimeout("slow"),
        httpx2.Response(200, text="third"),
    ]
    with pytest.warns(UserWarning) as caught:
        res = cn.content_negotiation(ids=ids, citation_format="text", timeout=2.5)

    assert [(c.args[0], c.kwargs["timeout"]) for c in cn_get.call_args_list] == [
        (f"https://doi.org/{doi}", 2.5) for doi in ids
    ]
    assert res == ["first", None, "third"]
    assert len(caught) == 1
    assert str(caught[0].message) == f"ReadTimeout: {ids[1]}"


def test_content_negotiation_singleton_list_timeout(cn_get):
    cn_get.side_effect = httpx2.ConnectTimeout("slow")
    with pytest.warns(UserWarning) as caught:
        res = cn.content_negotiation(ids=["10.1/a"], citation_format="text")
    cn_get.assert_called_once()
    assert res == [None]
    assert [str(w.message) for w in caught] == ["ConnectTimeout: 10.1/a"]


def test_content_negotiation_multiple_timeouts(cn_get):
    cn_get.side_effect = [
        httpx2.ConnectTimeout("slow"),
        httpx2.ReadTimeout("slow"),
        httpx2.Response(200, text="third"),
    ]
    with pytest.warns(UserWarning) as caught:
        res = cn.content_negotiation(
            ids=["10.1/a", "10.1/b", "10.1/c"], citation_format="text"
        )
    assert cn_get.call_count == 3
    assert res == [None, None, "third"]
    assert [str(w.message) for w in caught] == [
        "ConnectTimeout: 10.1/a",
        "ReadTimeout: 10.1/b",
    ]


@pytest.mark.parametrize(
    "ids, error",
    [
        ("10.1/a", httpx2.ConnectTimeout("slow")),
        (["10.1/a"], httpx2.UnsupportedProtocol("ftp://")),
        (["10.1/a"], TypeError("bad argument")),
    ],
)
def test_content_negotiation_propagates_get_error(cn_get, ids, error):
    cn_get.side_effect = error
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with pytest.raises(type(error)) as exc:
            cn.content_negotiation(ids=ids, citation_format="text")
    cn_get.assert_called_once()
    assert exc.value is error
    assert not caught


def test_content_negotiation_404(cn_get):
    request = httpx2.Request("GET", "https://doi.org/10.1/a")
    cn_get.return_value = httpx2.Response(404, request=request)
    with pytest.raises(httpx2.HTTPStatusError):
        cn.content_negotiation(ids="10.1/a", citation_format="text")
    with pytest.warns(UserWarning, match="404: https://doi.org/10.1/a"):
        res = cn.content_negotiation(ids=["10.1/a"], citation_format="text")
    assert res == [None]


@pytest.mark.parametrize(
    "ids, citation_format, error",
    [
        (42, "text", TypeError),
        (["10.1/a", None], "text", TypeError),
        (["10.1/a"], "unknown", KeyError),
    ],
)
def test_content_negotiation_invalid_input_before_get(
    cn_get, ids, citation_format, error
):
    with pytest.raises(error):
        cn.content_negotiation(ids=ids, citation_format=citation_format)
    cn_get.assert_not_called()


# errors
@no_type_check
def test_content_negotiation_ids_missing():
    with pytest.raises(TypeError):
        cn.content_negotiation()


@no_type_check
def test_content_negotiation_ids_none():
    with pytest.raises(TypeError):
        cn.content_negotiation(ids=None)


@pytest.mark.vcr
def test_content_negotiation_raises_an_http_error_with_bad_requests():
    with pytest.raises(HTTPError):
        cn.content_negotiation(ids="10.1126/foo")


# warnings
@no_type_check
@pytest.mark.vcr
def test_content_negotiation_throws_warnings():
    with pytest.warns(UserWarning):
        cn.content_negotiation(ids=["10.1126/science.169.3946.635", "foo"])


@no_type_check
@pytest.mark.vcr
def test_content_negotiation_throws_warnings_can_be_suppressed():
    warnings.filterwarnings("ignore")
    x = cn.content_negotiation(ids=["10.1126/science.169.3946.635", "foo"])
    assert isinstance(x, list)
    warnings.filterwarnings("default")
