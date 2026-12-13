import pytest

from app.routers.dpp_file import imported_title


@pytest.mark.parametrize("manufacturer,model,title", [
    ("Acme", "P-1", "Imported AAS: Acme P-1"),
    ("Acme", None, "Imported AAS: Acme"),
    (None, "", "Imported AAS: Unknown"),
])
def test_missing_parts_are_left_out_of_the_title(manufacturer, model, title):
    assert imported_title(manufacturer, model) == title
