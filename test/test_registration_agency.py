from typing import no_type_check

import pytest
from httpx2 import HTTPError

from habanero import Crossref

cr = Crossref()


@pytest.mark.vcr
def test_registration_agency():
    """registration agency"""
    res = cr.registration_agency("10.1126/science.169.3946.635")
    assert isinstance(res, str)


@pytest.mark.vcr
def test_registration_agency_unicode():
    """registration agency- unicode"""
    res = cr.registration_agency("10.1126/science.169.3946.635")
    assert isinstance(res, str)


@pytest.mark.vcr
def test_registration_agency_list_of_one_returns_list():
    """registration agency - a list of one id still gives a list"""
    res = cr.registration_agency(["10.1126/science.169.3946.635"])
    assert isinstance(res, list)
    assert len(res) == 1
    assert isinstance(res[0], str)


@no_type_check
@pytest.mark.vcr
def test_registration_agency_bad_request():
    """registration agency - bad request"""
    with pytest.raises(HTTPError):
        cr.registration_agency(5)
