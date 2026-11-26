from .request_class import Request
from .request_helpers import _get, build_params, validate_agency


def request(
    cr,
    path,
    ids=None,
    query=None,
    filters=None,
    offset=None,
    limit=None,
    sample=None,
    sort=None,
    order=None,
    facet=None,
    select=None,
    works=None,
    cursor=None,
    cursor_max=5000,
    agency=False,
    progress_bar=False,
    should_warn=False,
    response_validator=None,
    **kwargs,
):
    """Route collection and ID requests, delegating works lists to Request."""
    url = cr.base_url + path
    payload = build_params(
        query=query,
        filters=filters,
        offset=offset,
        limit=limit,
        sample=sample,
        sort=sort,
        order=order,
        facet=facet,
        select=select,
        cursor=cursor,
        cursor_max=cursor_max,
        **kwargs,
    )

    if ids is None:
        coll = _get(
            url.strip("/"),
            payload,
            client=cr._http,
            mailto=cr.mailto,
            ua_string=cr.ua_string,
            timeout=cr.timeout,
            should_warn=should_warn,
            validator=response_validator,
        )
    else:
        if isinstance(ids, str):
            ids = ids.split()
        if isinstance(ids, int):
            ids = [ids]

        coll = []
        for i in range(len(ids)):
            if works:
                res = Request(
                    cr.mailto,
                    cr.ua_string,
                    cr.timeout,
                    url,
                    str(ids[i]) + "/works",
                    query,
                    filters,
                    offset,
                    limit,
                    sample,
                    sort,
                    order,
                    facet,
                    select,
                    cursor,
                    cursor_max,
                    None,
                    progress_bar,
                    client=cr._http,
                    **kwargs,
                ).do_request(should_warn=should_warn)
                coll.append(res)
            else:
                endpt = url + str(ids[i]) + "/agency" if agency else url + str(ids[i])
                endpt = endpt.strip("/")
                res = _get(
                    endpt,
                    payload,
                    client=cr._http,
                    mailto=cr.mailto,
                    ua_string=cr.ua_string,
                    timeout=cr.timeout,
                    should_warn=should_warn,
                    warning_id=ids[i],
                    validator=validate_agency if agency else response_validator,
                )
                coll.append(res)

        if len(coll) == 1:
            coll = coll[0]

    return coll
