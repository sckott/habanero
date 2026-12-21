import math

import httpx2
from tqdm import tqdm

from .request_helpers import _get, build_params


class Request:
    """
    Execute works-list requests, including cursor pagination.
    """

    def __init__(
        self,
        mailto,
        ua_string,
        timeout,
        url,
        path,
        query=None,
        filters=None,
        offset=None,
        limit=None,
        sample=None,
        sort=None,
        order=None,
        facet=None,
        select=None,
        cursor=None,
        cursor_max=5000,
        agency=False,
        progress_bar=False,
        *,
        client=None,
        **kwargs,
    ):
        # anything with a `.get(url, params=, headers=, timeout=)` method:
        # an httpx2.Client (connection reuse), or the httpx2 module as fallback
        self.client = client if client is not None else httpx2
        self.mailto = mailto
        self.ua_string = ua_string
        self.timeout = timeout
        self.url = url
        self.path = path
        self.query = query
        self.filters = filters
        self.offset = offset
        self.limit = limit
        self.sample = sample
        self.sort = sort
        self.order = order
        self.facet = facet
        self.select = select
        self.cursor = cursor
        self.cursor_max = cursor_max
        self.agency = agency
        self.progress_bar = progress_bar
        self.kwargs = kwargs

    def _url(self):
        tmpurl = self.url + self.path
        return tmpurl.strip("/")

    def payload(self):
        """Validate parameters and build the query string parameters
        that are sent with the request"""
        return build_params(
            query=self.query,
            filters=self.filters,
            offset=self.offset,
            limit=self.limit,
            sample=self.sample,
            sort=self.sort,
            order=self.order,
            facet=self.facet,
            select=self.select,
            cursor=self.cursor,
            cursor_max=self.cursor_max,
            **self.kwargs,
        )

    def do_request(self, should_warn=False):
        """Run the request.

        Without a cursor this returns a single response dict. With a cursor it
        always returns a list of page responses, even if one page sufficed.
        Returns None if the (first) request failed and ``should_warn`` is set.
        """
        payload = self.payload()

        js = self._req(payload=payload, should_warn=should_warn)
        if js is None:
            return js
        cu = js["message"].get("next-cursor")
        max_avail = js["message"]["total-results"]
        res = self._redo_req(js, payload, cu, max_avail, should_warn)
        return res

    def _redo_req(self, js, payload, cu, max_avail, should_warn):
        # cursor_max=None means no cap: page until everything is retrieved
        cursor_max = math.inf if self.cursor_max is None else self.cursor_max
        first_n = len(js["message"]["items"])

        if cu is not None and cursor_max > first_n:
            res = [js]
            total = first_n

            # progress bar setup
            pbar = None
            if self.progress_bar:
                actual_max = min(cursor_max, max_avail)
                runs = math.ceil(actual_max / (self.limit or 20))
                pbar = tqdm(total=max(runs - 1, 0))

            try:
                while cu is not None and cursor_max > total and total < max_avail:
                    payload["cursor"] = cu
                    out = self._req(payload=payload, should_warn=should_warn)
                    if out is None:
                        # request failed and should_warn=True: the warning was
                        # already issued, so keep the pages retrieved so far
                        break
                    items = out["message"]["items"]
                    if not items:
                        # an empty page can still carry a next-cursor; stop
                        # rather than loop forever
                        break
                    cu = out["message"].get("next-cursor")
                    res.append(out)
                    total += len(items)
                    if pbar is not None:
                        pbar.update(1)
            finally:
                if pbar is not None:
                    pbar.close()
            return res
        else:
            return [js] if self.cursor is not None else js

    def _req(self, payload, should_warn):
        return _get(
            self._url(),
            payload,
            client=self.client,
            mailto=self.mailto,
            ua_string=self.ua_string,
            timeout=self.timeout,
            should_warn=should_warn,
        )
