.. _exceptions:

Exceptions
==========

.. py:module:: habanero

All HTTP entry points (``Crossref``, content negotiation, CSL styles and citation
counts) use the same exception policy::

    Error
    ├── RequestError
    ├── NetworkError
    │   └── TimeoutError
    ├── ResponseError
    └── IncompatibleParameterError (also a TypeError)

* ``RequestError`` means an unsuccessful HTTP status, regardless of the response
  body's format. ``status_code``, ``error`` and ``response`` describe the failure.
* ``TimeoutError`` means a connect, read, write or connection-pool timeout.
* ``NetworkError`` covers other request-execution failures, including connection,
  protocol, proxy and redirect failures. ``request`` and ``url`` identify the
  request when available. These exceptions do not have an HTTP status code.
* ``ResponseError`` means the expected JSON/XML could not be decoded or required
  response fields were missing or invalid. ``response`` and ``status_code`` are
  available when the HTTP client returned a response; otherwise they are ``None``.
  ``request`` and ``url`` provide request context when available.

Translated exceptions retain the original exception in ``__cause__``. Content
type and response-structure checks have no underlying exception to chain.
Content negotiation returns citation text as-is; it does not validate every
supported citation format.

Use qualified names to distinguish ``habanero.TimeoutError`` from Python's
built-in ``TimeoutError``. Catch it before ``NetworkError``::

    import habanero

    with habanero.Crossref() as cr:
        try:
            work = cr.works(ids="10.1126/science.169.3946.635")
        except habanero.TimeoutError as exc:
            print("Timed out:", exc.url)
        except habanero.NetworkError as exc:
            print("Request could not complete:", exc.url)
        except habanero.RequestError as exc:
            print("HTTP failure:", exc.status_code, exc.error)
        except habanero.ResponseError as exc:
            print("Unusable response:", exc)

Warnings and retries
--------------------

``Crossref`` retries transient failures before translating the final failure.
The retry statuses, limits and delays have not changed. The standalone content
negotiation, style and citation-count functions do not gain automatic retries.

``warn=True`` on supported Crossref methods suppresses only HTTP status failures,
returning ``None`` for failed requests and keeping earlier cursor pages.
Multi-ID content negotiation similarly warns and returns ``None`` for each failed
HTTP response; a single ID raises ``RequestError``. Neither mode suppresses
transport failures, decoding failures or invalid response structures.

Argument validation continues to use ``TypeError`` and ``ValueError``.
``IncompatibleParameterError`` can be caught as either ``Error`` or ``TypeError``.
A valid citation-count response with no count still raises ``ValueError``.
Invalid URLs, invalid client arguments and unrelated programming errors are not
blanket-wrapped.

Migration (breaking change)
---------------------------

This policy is intended for the next major release:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Previous behavior
     - New behavior
   * - JSON HTTP failure: ``RequestError``
     - ``RequestError`` (existing positional arguments, properties and string
       representation retained)
   * - Non-JSON HTTP failure, or native HTTP status errors from standalone functions
     - ``RequestError``
   * - Crossref ``RuntimeError`` or native transport exceptions
     - ``NetworkError`` or its ``TimeoutError`` subclass
   * - Non-JSON success: ``RequestError`` (sometimes reporting status 200)
     - ``ResponseError``, retaining the actual status
   * - JSON/XML parsing errors or missing fields consumed by habanero
     - ``ResponseError``

Replace catches of ``httpx2.HTTPStatusError`` with ``habanero.RequestError``.
Replace transport-related ``RuntimeError`` catches with ``habanero.NetworkError``.
For more specific transport details, inspect ``__cause__`` rather than parsing
the exception message. ``habanero.Error`` catches package operational errors,
but is not a catch-all for ordinary Python argument-validation errors.

Reference
---------

.. autoclass:: Error

.. autoclass:: RequestError

.. autoclass:: NetworkError

.. autoclass:: TimeoutError

.. autoclass:: ResponseError

.. autoclass:: IncompatibleParameterError
