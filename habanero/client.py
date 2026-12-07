"""HTTP client setup shared by the Crossref and Beta classes"""

import weakref
from types import TracebackType
from typing import Any

import httpx2

from .retry import RetryingClient


class BaseClient:
    """Settings, connection reuse, retries, and closing for Crossref API classes

    Not used directly; see :class:`~habanero.Crossref` for the parameters.
    """

    def __init__(
        self,
        base_url: str = "https://api.crossref.org",
        mailto: str | None = None,
        ua_string: str | None = None,
        timeout: int = 5,
        retries: int = 3,
        backoff_factor: float = 1.0,
        client: httpx2.Client | None = None,
    ) -> None:
        if isinstance(retries, bool) or not isinstance(retries, int):
            raise TypeError("retries must be an int")
        if retries < 0:
            raise ValueError("retries must be >= 0")
        if isinstance(backoff_factor, bool) or not isinstance(
            backoff_factor, (int, float)
        ):
            raise TypeError("backoff_factor must be a number")
        if backoff_factor < 0:
            raise ValueError("backoff_factor must be >= 0")
        self.base_url = base_url
        self.mailto = mailto
        self.ua_string = ua_string
        self.timeout = timeout
        self.retries = retries
        self.backoff_factor = backoff_factor
        self._client = client
        self._owns_client = client is None
        self._finalizer: weakref.finalize | None = None

    @property
    def client(self) -> httpx2.Client:
        """The HTTP client used for requests, created on first use"""
        if self._client is None:
            self._client = httpx2.Client()
            self._owns_client = True
            # close the client if the user never calls close()
            self._finalizer = weakref.finalize(self, self._client.close)
        return self._client

    @property
    def _http(self) -> RetryingClient:
        """`client` plus retrying, using the current retry settings"""
        return RetryingClient(self.client, self.retries, self.backoff_factor)

    def close(self) -> None:
        """Close the HTTP client created by this object, if any

        A client passed in via the `client` parameter is left open. The object
        remains usable; a new client is created on the next request.
        """
        if self._client is not None and self._owns_client:
            if self._finalizer is not None:
                self._finalizer.detach()
                self._finalizer = None
            self._client.close()
            self._client = None

    def __enter__(self) -> "BaseClient":  # noqa: PYI034 (typing.Self needs py3.11)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def __getstate__(self) -> dict[str, Any]:
        # an open HTTP client can't be pickled/copied; a new one is made on use
        state = self.__dict__.copy()
        state["_client"] = None
        state["_owns_client"] = True
        state["_finalizer"] = None
        return state

    def __repr__(self):
        return f"""<{type(self).__name__} \nURL: {self.base_url}\nMAILTO: {self.mailto}\nADDITIONAL UA STRING: {self.ua_string}\nTimeout: {self.timeout}\n>"""
