import importlib.util
import sys
import types

# The RDF converter is proprietary and not in git. This stand-in only repeats the data,
# enough for the tests of what happens around the conversion
if "app.rdf_converter" not in sys.modules and importlib.util.find_spec("app.rdf_converter") is None:
    converter = types.ModuleType("app.rdf_converter")
    converter.convert_dpp_to_rdf = lambda dpp: f"# {dpp.dpp_data}"  # a Turtle comment: valid, no triples
    converter.STAND_IN = True
    sys.modules["app.rdf_converter"] = converter
