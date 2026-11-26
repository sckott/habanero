import warnings
from typing import Any
from xml.dom import minidom
from xml.dom.minidom import Text
from xml.parsers.expat import ExpatError

from ..exceptions import ResponseError
from ..habanero_utils import make_ua
from ..http import get_response

OPENURL_BASE: str = "https://doi.crossref.org/openurl"


def citation_count(
    doi: str,
    email: str | None = None,
    key: str | None = None,
    **kwargs,
) -> int:
    """
    Get a citation count with a DOI

    :param doi: DOI, digital object identifier. required.
    :param email: your email address. required.
    :param key: Deprecated, use `email` instead.

    See https://www.crossref.org/documentation/retrieve-metadata/openurl/
    for more info on this Crossref API service.

    Usage::

        from habanero import counts
        counts.citation_count(doi = "10.1371/journal.pone.0042793")
        counts.citation_count(doi = "10.1016/j.fbr.2012.01.001")

        # DOI not found, correctly raises ValueError
        counts.citation_count(doi = "10.1016/j.fbr.2012")
    """
    if key is not None:
        warnings.warn(
            "the `key` parameter is deprecated, use `email` instead",
            DeprecationWarning,
            stacklevel=2,
        )
        if email is None:
            email = key

    if not email:
        raise ValueError("`email` is required")

    args = {"id": "doi:" + doi, "pid": email, "noredirect": True, "format": "unixsd"}
    new_args: dict[str, Any] = {k: v for k, v in args.items() if v}
    res = get_response(OPENURL_BASE, params=new_args, headers=make_ua(), **kwargs)
    try:
        xmldoc = minidom.parseString(res.content)
    except (ExpatError, LookupError, UnicodeError) as exc:
        raise ResponseError("Invalid citation-count XML", response=res) from exc
    for item in xmldoc.getElementsByTagName("crm-item"):
        if item.getAttribute("name") == "citedby-count":
            text = "".join(n.data for n in item.childNodes if isinstance(n, Text))
            try:
                return int(text)
            except ValueError as exc:
                raise ResponseError("Invalid citation count", response=res) from exc

    raise ValueError(f"citedby-count not found for DOI: {doi}")
