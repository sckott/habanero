class Error(Exception):
    """Base class for habanero's operational and custom parameter errors."""


class RequestError(Error):
    """An unsuccessful HTTP status, with ``status_code``, ``error`` and ``response``.

    The two positional arguments and their string representation are retained
    for compatibility. ``response`` is optional for manually constructed errors.
    """

    def __init__(self, *args, response=None):
        super().__init__(*args)
        self.response = response

    @property
    def status_code(self):
        return self.args[0]

    @property
    def error(self):
        return self.args[1]

    def __str__(self):
        return f'({self.status_code}) caused by "{self.error}"'


class NetworkError(Error):
    """The request could not complete (including transport and redirect failures).

    ``request`` is the underlying HTTP request, when available; ``url`` is its
    URL as a string. There is no HTTP status code.
    """

    def __init__(self, message, *, request=None, url=None):
        super().__init__(message)
        self.request = request
        self.url = str(request.url) if request is not None else url


class TimeoutError(NetworkError):
    """A connect, read, write or connection-pool timeout."""


class ResponseError(Error):
    """A response could not be decoded or lacked required content.

    ``response`` and ``status_code`` are available when a response was received.
    ``request`` and ``url`` identify the request even if decoding failed before
    the HTTP client returned a response.
    """

    def __init__(self, message, *, response=None, request=None, url=None):
        super().__init__(message)
        self.response = response
        self.status_code = response.status_code if response is not None else None
        if request is None and response is not None:
            try:
                request = response.request
            except RuntimeError:
                # A manually constructed response may have no request attached.
                pass
        self.request = request
        self.url = str(request.url) if request is not None else url


class IncompatibleParameterError(Error, TypeError):
    """An argument is not supported by the selected operation."""
