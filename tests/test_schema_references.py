import json
from pathlib import Path
import re
import unittest

from jsonschema import Draft4Validator, ValidationError
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource
from referencing.jsonschema import DRAFT4


ROOT = Path(__file__).resolve().parents[1]
RAW_BASE = "https://raw.githubusercontent.com/route4me/route4me-json-schemas/master/"


def retrieve_local_schema(uri):
	# Resolve only this checkout. Unknown or external URLs never access the network.
	if not uri.startswith(RAW_BASE):
		raise NoSuchResource(ref=uri)
	path = (ROOT / uri[len(RAW_BASE):]).resolve()
	if not path.is_relative_to(ROOT) or not path.is_file():
		raise NoSuchResource(ref=uri)
	return Resource.from_contents(json.loads(path.read_text()), default_specification=DRAFT4)


class SchemaReferenceTests(unittest.TestCase):
	def test_reference_keywords_use_json_content_urls(self):
		pattern = re.compile(r'"(?:\$ref|id)"\s*:\s*"https://github\.com/route4me/route4me-json-schemas/blob/master/')
		for extension in ("json", "dtd"):
			for path in ROOT.rglob(f"*.{extension}"):
				with self.subTest(path=str(path.relative_to(ROOT))):
					self.assertIsNone(pattern.search(path.read_text()))

	def test_nested_consumer_references_offline(self):
		registry = Registry(retrieve=retrieve_local_schema)
		cases = (
			("Orders_response", {"results": [{"order_id": 123}]}, {"results": [{"order_id": "invalid"}]}),
			("Avoidance_zone", {"orders": [{"order_id": 123}]}, {"orders": [{"order_id": "invalid"}]}),
			("HybridDepots", {"new_depots": [{"lat": 37.7749, "lng": -122.4194}]}, {"new_depots": [{"lat": "invalid"}]}),
			("Route", {"addresses": [{"lat": 37.7749}], "original_route": {"addresses": [{"lat": 0}]}}, {"original_route": {"addresses": [{"lat": "invalid"}]}}),
			("Route", {"links": {"view": "/route"}}, {"links": {"view": 4}}),
			("Route", {"tracking_history": [{"m": 12}]}, {"tracking_history": [{"m": "invalid"}]}),
			(
				"oa/User_telematics_vendor_update",
				{"vendor_id": "7", "payload": {"is_active": True}},
				{"vendor_id": "7", "payload": {"is_active": "yes"}},
			),
		)
		for name, valid, invalid in cases:
			for extension in ("json", "dtd"):
				with self.subTest(name=name, extension=extension):
					schema = json.loads((ROOT / f"{name}.{extension}").read_text())
					validator = Draft4Validator(schema, registry=registry)
					validator.validate(valid)
					with self.assertRaises(ValidationError):
						validator.validate(invalid)
