from typing import overload

from ..cnrequest import CNRequest
from .constants import CN_BASE_URL


@overload
def content_negotiation(
    ids: str,
    citation_format: str = ...,
    style: str = ...,
    locale: str = ...,
    url: str = ...,
    **kwargs,
) -> str: ...


@overload
def content_negotiation(
    ids: list[str],
    citation_format: str = ...,
    style: str = ...,
    locale: str = ...,
    url: str = ...,
    **kwargs,
) -> list[str | None]: ...


def content_negotiation(
    ids: str | list[str],
    citation_format: str = "bibtex",
    style: str = "apa",
    locale: str = "en-US",
    url: str = "",
    **kwargs,
) -> str | list[str | None]:
    """
    Get citations in various formats from CrossRef

    Supports DOIs from Crossref, Datacite and Medra

    :param ids: required. a single DOI (a string) or many DOIs (a list of
        strings). A string is always treated as one DOI; it is not split on
        whitespace.
    :param citation_format: Name of the format. One of "rdf-xml", "turtle", "citeproc-json",
        "citeproc-json-ish", "text", "ris", "bibtex" (Default), "crossref-xml",
        "datacite-xml","bibentry", or "crossref-tdm"
    :param style: A CSL style (for text format only). See :func:`~habanero.cn.csl_styles`
        for options. Default: "apa". If there's a style that CrossRef doesn't support
        you'll get a `(500) Internal Server Error`
    :param locale: Language locale. See `locale.locale_alias`
    :param url: Base URL for the content negotiation request. Default: `https://doi.org`
    :param kwargs: any additional arguments will be passed on to `httpx2.get`
    :returns: a `str` when `ids` is a `str`, or a `list` with one entry per
        DOI (`None` for DOIs that failed) when `ids` is a `list`, even if the
        list has only one DOI. The strings can be parsed to various formats
        depending on what format you request (e.g., JSON vs. XML vs. bibtex)
    :rtype: str | list[str | None]

    See https://citation.crosscite.org/docs.html for details

    To make for a nicer user experience, when a list of DOIs is passed to
    `ids` we'll throw a warning instead of stopping with an error to be able
    to try to fetch data for all DOIs given. When a single DOI string is passed
    to `ids` we will fail with error message. A UserWarning is thrown when a DOI
    is not found or there's a problem with fetching the citation for a DOI.
    You can suppress these warnings with :code:`warnings.filterwarnings('ignore')`.

    Usage::

        from habanero import cn
        cn.content_negotiation(ids = "10.1126/science.169.3946.635")

        # A Medra DOI
        cn.content_negotiation(ids = "10.1400/22888")

        # get citeproc-json
        cn.content_negotiation(ids = '10.1126/science.169.3946.635', citation_format = "citeproc-json")

        # some other formats
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "rdf-xml")
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "crossref-xml")
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "text")

        # return an R bibentry type
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "bibentry")

        # return an apa style citation
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "text", style = "apa")
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "text", style = "elsevier-harvard")
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "text", style = "ecoscience")
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "text", style = "heredity")
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", citation_format = "text", style = "oikos")

        # Using DataCite DOIs
        ## some formats don't work
        # cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "crossref-xml")

        ## But most do work
        cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "crossref-tdm")
        cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "datacite-xml")
        cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "turtle")
        cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "ris")
        cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "bibtex")
        cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "bibentry")
        cn.content_negotiation(ids = "10.15468/t4rau8", citation_format = "bibtex")

        # many DOIs
        dois = ['10.5167/UZH-30455','10.5167/UZH-49216','10.5167/UZH-503', '10.5167/UZH-38402','10.5167/UZH-41217']
        x = cn.content_negotiation(ids = dois)

        # Use a different base url
        url = "http://dx.doi.org"
        cn.content_negotiation(ids = "10.1126/science.169.3946.635", url = url)
    """
    if not url:
        url = CN_BASE_URL

    return CNRequest(url, ids, citation_format, style, locale, **kwargs)
