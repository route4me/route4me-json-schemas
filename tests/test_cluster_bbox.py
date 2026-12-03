import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class ClusterBoundingBoxTests(unittest.TestCase):
	def test_cluster_bounds_are_nested_coordinate_arrays(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/address-book.json").read_text())
		schema = document["components"]["schemas"]["Cluster"]
		validator = Draft4Validator(schema)
		payload = {"address_1": "Example", "cached_lat": -60.4561, "cached_lng": -113.017, "bbox": schema["properties"]["bbox"]["example"]}
		validator.validate(payload)
		for invalid in ([1, 2], [["1", 2]], [None], "not coordinates"):
			with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
				validator.validate({**payload, "bbox": invalid})
