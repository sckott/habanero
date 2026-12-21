from .request_class import Request
from .request_helpers import _get, build_params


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
    **kwargs,
):
    """Route collection and ID requests, delegating works lists to Request.

    The return shape depends only on the type of ``ids``, never on how many
    there are: ``None`` gives a single response; a ``str`` or ``int`` gives
    the response for that one id; a ``list`` gives a list with one response
    per id (even if the list has a single item).
    """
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
        )
    else:
        single = isinstance(ids, (str, int))
        id_list = [ids] if single else list(ids)

        coll = []
        for i in range(len(id_list)):
            if works:
                res = Request(
                    cr.mailto,
                    cr.ua_string,
                    cr.timeout,
                    url,
                    str(id_list[i]) + "/works",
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
                endpt = (
                    url + str(id_list[i]) + "/agency"
                    if agency
                    else url + str(id_list[i])
                )
                endpt = endpt.strip("/")
                res = _get(
                    endpt,
                    payload,
                    client=cr._http,
                    mailto=cr.mailto,
                    ua_string=cr.ua_string,
                    timeout=cr.timeout,
                    should_warn=should_warn,
                    warning_id=id_list[i],
                )
                coll.append(res)

        if single:
            coll = coll[0]

    return coll
