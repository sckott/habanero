Changelog
=========

DEVELOPMENT VERSION (to be v3)
--------------------
* New `beta` module for Crossref API routes still in beta: `from habanero import beta`, then `beta.Beta(mailto=...).data_citations()` for the data citation endpoint, the replacement for Event Data (#227)
* Removed vestigial code: unused modules `noworks.py` and `response.py`, an unreachable `urllib3` `ConnectTimeoutError` handler, and an unused attribute and `super().__init__()` call in `WorksContainer`.
* `urllib3` is no longer a dependency, and `packaging` is now only required with the optional `bibtex` extra (`pip install habanero[bibtex]`).
* The package version now lives in `habanero/_version.py`, which removes a circular import between `habanero/__init__.py` and `habanero_utils.py`.
* Updated known set of works route filters (#234) (#237) thanks @Ychris12138
* Renamed a number of arguments in methods/classes that were shadowing built-in names: `input` to `data` in `WorksContainer`; `type` to `route` in `filter_names` and `filter_details`; `format` to `citation_format` in `content_negotiation`; `filter` to `filters` in `Crossref` methods. (#222) (#223)
* Drop field queries that have values of None in internal method `filter_dict` (#232) thanks @ZacKienzle2
* Fixed filter name handling in `filter_handler`: `relation_type`, `relation_object` and `relation_object_type` are now sent to Crossref as `relation.type`, `relation.object` and `relation.object-type` (previously sent with hyphens, which Crossref rejected with a 400), and `full_text_application` no longer raises a `KeyError` and is sent as `full-text.application`. (#233) thanks @guillaumegay13
* Passing the old `filter` argument (now `filters`) to `Crossref` methods now raises an `IncompatibleParameterError` telling you to use `filters` instead. Previously `filter` was silently dropped, so the query ran with no filters applied at all. (#235)
* Passing an unknown keyword argument to `Crossref` methods now raises a `TypeError`.
* `Crossref` now keeps one `httpx2.Client` and reuses it for all requests, so multiple DOIs and the pages of a deep-paging `cursor` request share a connection instead of opening a new one (and repeating the TLS handshake) every time. Requests by id were about 2.5x faster in our benchmark (`benchmarks/bench_requests.py`). New: `Crossref.close()`, use as a context manager (`with Crossref() as cr:`), and an optional `client` parameter to pass in your own `httpx2.Client`. `mailto`, `ua_string` and `timeout` are still read on every request, so changing them on an existing object still works.
* Requests are now retried when they fail for a likely-temporary reason: HTTP 429 (rate limited), 502, 503 and 504, plus timeouts and dropped or refused connections. Up to 3 retries by default, waiting 1s, 2s, 4s (or as long as the `Retry-After` header says, unless that is over 60s). Set `retries` and `backoff_factor` on `Crossref` to change this; `retries=0` turns it off. Other errors (400, 404, 500, ...) are never retried, and when retries run out you get the same error as before. Each retry is logged at INFO level on the `habanero` logger.
* `WorksQuery.filter()` renamed to `WorksQuery.filters()` to match the `filters` parameter of `Crossref` methods. Also fixed a bug where `execute()`, `count()` and iteration raised an `IncompatibleParameterError` for any query that used it.
* Drop `api_key` parameter from `Crossref` class; that parameter was not used; and there's no API key for the public portion of the Crossref API.
* Change base URL used in `content_negotiation` to use `https` scheme intead of `http`.
* **Breaking:** return types no longer depend on how many ids or pages you get back. Now the type of `ids` decides: a single `str` (or `int`) returns one result (`dict`), and a `list` returns a `list` with one result per id, *even when the list has one item* (previously a one-item list returned a bare `dict`). This applies to `works`, `members`, `prefixes`, `funders`, `journals`, `types`, and `registration_agency` (a `str` now returns a `str` label instead of a one-item list; a `list` returns a `list` of labels) and `content_negotiation` (a `str` returns a `str`; a `list` always returns a `list`, with `None` for failures, and warns rather than raises for each failure). Requests using `cursor` now always return a `list` of pages, even if a single page was enough (previously a bare `dict`).
* **Breaking:** string `ids` are no longer split on whitespace. `ids="10.1/a 10.1/b"` used to be silently treated as two ids; it is now one id. Pass a `list` for many ids.
* `WorksQuery` now works with `.cursor()`: `execute()` returns what the wrapped `Crossref` method returns (a `list` of pages), iterating yields the items from every page (previously only the first), and `count()` ignores the cursor and makes a single request.
* Cursor paging fixes: with `warn=True` a failed page no longer raises a `TypeError`, paging stops and the pages retrieved so far are returned; `cursor_max=None` now means no cap (previously a `TypeError`); paging stops if a page comes back empty instead of looping forever.
* `citation_count()` changes: deprecate `key` parameter in favor of `email` and `email` is required; a DeprecationWarning is thrown if `key` is used; changed the base URL.
* Crossref collection, by-ID, and paginated requests now share parameter validation and HTTP error handling. JSON HTTP errors consistently raise `RequestError` (including string error messages); non-JSON HTTP errors retain `HTTPStatusError`. `warn=True` now suppresses either kind of HTTP status error on every route, returning `None` for failed requests and keeping earlier cursor pages. Invalid `cursor` and `cursor_max` types consistently raise `TypeError`.
* **Breaking:** all arguments after `ids` are now keyword-only in `Crossref.works`, `members`, `prefixes`, `funders`, `journals` and `types`, and all arguments to `Crossref.licenses` are keyword-only (it has no `ids`). The positional order differed between methods (e.g., `prefixes` has no `query`), so `cr.works(ids, "ecology")` is now a `TypeError`; write `cr.works(ids, query="ecology")`. `ids` can still be passed positionally.

2.9.2 (2026-06-17)
--------------------
* `httpx` replaced by `httpx2` throughout this package (#219)
* new class `WorksQuery`: a chainable query builder for any of the Crossref API queries that include `/works` (plain ol works, members, prefixes, etc.). (#220)
* added integrated checking of values passed to `facets`, `select`, `sort`, and field query parameters to avoid invalid queries before making a real HTTP request
* many internal refactoring improvements

2.4.0 (2026-06-04)
--------------------
* fixed return type declaration for Crossref.works (#204) thanks @StarryWorm
* use `with open()` context manager to properly close files in tests (#206) thanks @Stephen0512
* pyyaml package moved from dependencies to the optional dev depencies group (#210) thanks @hseg
* updated package for new filters; now documented options for the `select` parameter; documented new field queries; documented new facet count options (#218)

2.3.0 (2025-06-06)
--------------------
* Change `urllib3` version to `urllib3>=2.2.2,<3.0.0` to account for a security fix (#202) (#203)

2.2.0 (2025-02-04)
--------------------
* Make tests independent of optional dependency `bibtexparser` (#199) thanks @hseg !

2.0.0 (2024-11-25)
--------------------
* Now using `uv` to manage work on this package. See `Makefile` and GH Actions files for how it's used (#195)
* Moved `bibtexparser` from required dependency to optional, install with `pip install habanero[bibtex]` (#185)
* Added new `Crossref` instance variable `timeout` for the user to set a curl timeout for all requests using the instance of the class created with `timeout` (#111)
* Update Crossref issue tracker URL (#160)
* Replaced `requests` with `httpx` throughout this package. `requests` is on feature freeze (#196)

1.2.6 (2024-02-03)
--------------------
* mark two more tests for vcr to create cassettes for (both content_negotation tests) - no user facing changes (#114)
* habanero now conditionally uses bibtexparser to roundtrip bibtex to attempt to fix any bibtex that's not formatted correctly (#144) (#153)
* generalize handling  of field queries like `query.publisher-name` to allow all field queries, and any in the future (#150) (#152)
* improved error handling (#123)
* `ids` now a required param in the Crossref.prefixes method; improved crossef API error parsing (#116)

1.2.3 (2023-02-02)
--------------------
* now using typehints, tested on Python back to 3.6; though could work with older Python 3 versions. See the new docs for better information on types (#70)
* fixed problem with usage of `warn=True`; in a for loop, an internal variable `warning_thrown` wasn't being reset after each loop iteration, with the result that all objects returned after a warning was thrown were `None` regardless of the actual result. sorry about that!  (#112) (#113)

1.2.2 (2022-05-19)
--------------------
* Fixed class `WorksContainer` to work with cursor output of works results (e.g., `cr.works(query, cursor="*")`) (#106) thanks @IvanSterligov

1.2 (2022-03-27)
--------------------
* Added class `WorksContainer` to make handling works data easier (#101)
* changed master branch to main in github development repository (#103)
* exclude tests from install (#105)

1.0 (2021-11-12)
--------------------
* fixes to docs/contributing.rst and package level docs for habanero (#89) (#90) thanks @Daniel-Mietchen !
* fix limit and offset internal handling for `request` and `Request` (#91) thanks @Bubblbu !
* `content_negotation` throws warning now on 4xx/5xx status code to allow for bad DOIs alongside good DOIS (#92)
* add example to README for querying `works` by DOI (#93)
* fail better when json is not returned; try json.loads and catch ValueError (JSONDecodeError is a subclass of ValueError) (#97)
* funders, journals, members, prefixes, types and works gain `warn` parameter to optionally throw a warning instead of error if a DOI is not found - not found DOI with `warn=True` returns `None` (#69)

0.7.4 (2020-05-29)
--------------------
* `query.title` filter is deprecated, use `query.bibliographic` instead (#85)

0.7.2 (2019-12-12)
--------------------
* `Crossref()` class gains `ua_string` option to add an additional string to the user-agent sent with every request (#84)

0.7.0 (2019-11-08)
--------------------
* `filter_names()` and `filter_details()` altered to get metadata for works, members and funders filters; and added egs to members and funders methods for using filters (#67)
* many typos fixed (#80) thanks @Radcliffe !
* use of a progress bar is now possible when fetching works route data, only when doing deep paging, see `progress_bar` parameter (#77) (#82)
* `content_negotiation` fixes: `ids` parameter is now required (has no default), and must be a str or list of str (#83)
* no longer testing under Python 2

0.6.2 (2018-10-22)
--------------------
* changelog was missing from the pypi distribution, fixed now (#71)
* fixed `Crossref.registration_agency()` method, borked it up on a previous change (#72)
* set encoding on response text for `content_negotiation()` method to UTF-8 to fix encoding issues (#73)
* fix `Crossref.filter_names()` method; no sort on `dict_keys` (#76)

0.6.0 (2017-10-20)
--------------------
* Added verification and docs for additional Crossref search filters (#62)
* Big improvement to docs on readthedocs (#59)
* Added `mailto` support (#68) (#63) and related added docs about polite pool (#66)
* Added support for `select` parameter (#65)
* Added all new `/works` route filters, and simplified filter option handling within library (#60)

0.5.0 (2017-07-20)
--------------------
* Now using `vcrpy` to mock all unit tests (#54)
* Can now set your own base URL for content negotation (#37)
* Some field queries with `works()` were failing, but now seem to be working, likely due to fixes in Crossref API (#53)
* style input to `content_negotiation` was fixed (#57) (#58) thanks @talbertc-usgs
* Fix to `content_negotiation` when inputting a DOI as a unicode string (#56)

0.3.0 (2017-05-21)
--------------------
* Added more documentation for field queries, describing available fields that support field queries, and how to do field queries (#50)
* `sample` parameter maximum value is 100 - has been for a while, but wasn't updated in Crossref docs (#44)
* Updated docs that `facet` parameter can be a string query in addition to a boolean (#49)
* Documented new 10,000 max value for `/works` requests - that is, for the `offset` parameter - if you need more results than that use `cursor` (see https://github.com/CrossRef/rest-api-doc/blob/master/rest_api.md#deep-paging-with-cursors) (#47)
* Added to docs a bit about rate limiting, their current values, that they can change, and how to show them in verbose curl responses (#45)
* Now using `https://doi.org` for `cn.content_negotation` - and function gains new parameter `url` to  specify different base URLs for content negotiation (#36)
* Fixes to kwargs and fix docs for what can be passed to kwargs  (#41)
* Duplicated names passed to `filter` were not working - fixed now (#48)
* Raise proper HTTP errors when appropriate for `cn.content_negotiation` thanks @jmaupetit (#55)

0.2.6 (2016-06-24)
--------------------
* fixed problem with `cr.works()` where DOIs passed weren't making the correct API request to Crossref (#40)
* added support for field queries to all methods that support `/works` (<https://github.com/CrossRef/rest-api-doc/blob/master/rest_api.md#field-queries>) (#38)

0.2.2 (2016-03-09)
--------------------
* fixed some example code that included non-working examples (#34)
* fixed bug in `registration_agency()` method, works now! (#35)
* removed redundant `filter_names` and `filter_details` bits in docs

0.2.0 (2016-02-10)
--------------------
* user-agent strings now passed in every http request to Crossref, including a `X-USER-AGENT` header in case the `User-Agent` string is lost (#33)
* added a disclaimer to docs about what is actually searched when searching the Crossref API - that is, only what is returned in the API, so no full text or abstracts are searched (#32)
* improved http error parsing - now passes on the hopefully meaningful error messages from the Crossref API (#31)
* more tests added (#30)
* habanero now supports cursor for deep paging. note that cursor only works with requests to the `/works` route (#18)

0.1.3 (2015-12-02)
--------------------
* Fix wheel file to be a universal to install on python2 and python3 (#25)
* Added method `csl_styles` to get CSL styles for use in content negotiation (#27)
* More documentation for content negotiation (#26)
* Made note in docs that `sample` param ignored unless `/works` used (#24)
* Made note in docs that funders without IDs don't show up on the `/funders` route (#23)

0.1.1 (2015-11-17)
--------------------
* Fix readme

0.1.0 (2015-11-17)
--------------------
* Now compatible with Python 2x and 3x
* `agency()` method changed to `registration_agency()`
* New method `citation_count()` - get citation counts for DOIs
* New method `crosscite()` - get a citation for DOIs, only supports simple text format
* New method `random_dois()` - get a random set of DOIs
* Now importing `xml.dom` to do small amount of XML parsing
* Changed library structure, now with module system, separated into modules for the main Crossref search API (i.e., `api.crossref.org`) including higher level methods (e.g., `registration_agency`), content negotiation, and citation counts.

0.0.6 (2015-11-09)
--------------------
* First pypi release
