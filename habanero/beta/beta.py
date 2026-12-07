import re

from ..client import BaseClient
from ..request_helpers import _get


def _bare_doi(doi: str | None) -> str | None:
    """Drop any DOI URL prefix; the data citation API returns nothing with one"""
    if doi is None:
        return None
    return re.sub(
        r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi.strip(), flags=re.IGNORECASE
    )


class Beta(BaseClient):
    """
    Beta: Class for Crossref API routes that are still in beta

    Takes the same parameters as :class:`~habanero.Crossref` (`base_url`,
    `mailto`, `ua_string`, `timeout`, `retries`, `backoff_factor`, `client`),
    and likewise reuses one connection and retries temporary failures.

    Beta routes may change or go away, so their output may change between
    habanero releases. Crossref asks beta users to identify themselves, so
    set `mailto` once when you create the object.

    **Includes methods matching Crossref API beta routes**

    * /beta/datacitations - :func:`~habanero.beta.Beta.data_citations`

    **Doing setup**::

        from habanero import beta
        b = beta.Beta(mailto = "name@example.com")
        b.data_citations(object_id = "10.1037/t00742-000")
    """

    def data_citations(
        self,
        subject_id: str | None = None,
        object_id: str | None = None,
        member_id: str | int | None = None,
        relation: str | None = None,
        from_created_date: str | None = None,
        until_created_date: str | None = None,
        page: int = 0,
        limit: int = 20,
    ) -> dict:
        """
        Search data citations: links between Crossref works and datasets

        Uses Crossref's data citation endpoint, the replacement for Event Data.
        See https://www.crossref.org/documentation/retrieve-metadata/data-citations/
        and https://api.crossref.org/beta/datacitations/swagger

        :param subject_id: DOI of the citing work
        :param object_id: DOI of the cited dataset
        :param member_id: Crossref member ID of the citing work
        :param relation: Relation type, e.g., `references`. An unknown relation
            type returns no results rather than an error
        :param from_created_date: Citations added after this date and/or time,
            e.g., `2026-01-20`, `2026-01`, or `2026-01-20T00:00:00`
        :param until_created_date: Citations added up to and including this date
            and/or time, in the same formats as `from_created_date`
        :param page: Page of results to return, starting from 0. Default: 0.
            The next page is given in `message["next-page"]`, which is `None`
            on the last page
        :param limit: Number of results per page. Default: 20. Max: 1000
        :rtype: dict

        Usage::

            from habanero import beta
            b = beta.Beta(mailto = "name@example.com")
            b.data_citations(object_id = "10.1037/t00742-000")
            b.data_citations(member_id = 78, limit = 5)
            b.data_citations(
                from_created_date = "2026-01-20T00:00:00",
                until_created_date = "2026-01-21T12:00:00",
            )
        """
        params = {
            "subject-id": _bare_doi(subject_id),
            "object-id": _bare_doi(object_id),
            "member-id": member_id,
            "relation": relation,
            "from-created-date": from_created_date,
            "until-created-date": until_created_date,
            "page": page,
            "rows": limit,
        }
        params = {k: str(v) for k, v in params.items() if v is not None}
        return _get(
            self.base_url.rstrip("/") + "/beta/datacitations",
            params,
            client=self._http,
            mailto=self.mailto,
            ua_string=self.ua_string,
            timeout=self.timeout,
        )
