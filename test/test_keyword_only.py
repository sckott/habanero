import pytest

from habanero import Crossref

cr = Crossref()


@pytest.mark.parametrize(
    "call",
    [
        lambda: cr.works("10.1371/journal.pone.0033693", "ecology"),
        lambda: cr.members(98, "ecology"),
        lambda: cr.prefixes("10.1016", {"has_orcid": True}),
        lambda: cr.funders("100000001", "ecology"),
        lambda: cr.journals("1803-2427", "ecology"),
        lambda: cr.types("journal-article", "ecology"),
        lambda: cr.licenses("creative"),
    ],
)
def test_arguments_after_ids_are_keyword_only(call):
    with pytest.raises(TypeError, match="positional argument"):
        call()
