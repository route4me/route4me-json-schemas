import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator


class AvoidanceZoneExamplesTests(unittest.TestCase):
	def test_territory_examples_validate_for_requests_and_responses(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/avoidance-zones.json").read_text())
		for name in ("Territory_territory", "ResponseOne_territory"):
			with self.subTest(schema=name):
				schema = document["components"]["schemas"][name]
				data = schema["properties"]["data"]["example"]
				Draft4Validator(schema).validate({"type": "circle", "data": data})
