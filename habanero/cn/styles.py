import re

from ..exceptions import ResponseError
from ..http import get_response, response_json


def csl_styles(**kwargs) -> list:
    """
    Get list of styles from https://github.com/citation-style-language/styles

    :param kwargs: any additional arguments will be passed on to `httpx2.get`
    :rtype: list, of CSL styles

    Usage::

        from habanero import cn
        cn.csl_styles()
    """
    base = "https://api.github.com/repos/citation-style-language/styles"
    tt = get_response(base + "/commits?per_page=1", **kwargs)
    commres = response_json(tt)
    if (
        not isinstance(commres, list)
        or not commres
        or not isinstance(commres[0], dict)
        or not isinstance(commres[0].get("sha"), str)
        or not commres[0]["sha"]
    ):
        raise ResponseError("Missing styles commit SHA", response=tt)
    sha = commres[0]["sha"]
    sty = get_response(base + "/git/trees/" + sha, **kwargs)
    res = response_json(sty)
    if (
        not isinstance(res, dict)
        or not isinstance(res.get("tree"), list)
        or not all(
            isinstance(item, dict) and isinstance(item.get("path"), str)
            for item in res["tree"]
        )
    ):
        raise ResponseError("Invalid styles tree", response=sty)
    files = [z["path"] for z in res["tree"]]
    matches = [re.search(".csl", g) for g in files]
    csls = [x.string for x in filter(None, matches)]
    return [re.sub(".csl", "", x) for x in csls]
