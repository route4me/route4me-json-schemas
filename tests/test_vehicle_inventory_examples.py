import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class VehicleInventoryExamplesTests(unittest.TestCase):
	def test_custom_data_examples_are_arrays_of_json_strings(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/vehicle-inventories.json").read_text())
		schemas = document["components"]["schemas"]
		for schema in (schemas["ExecuteOrderRequest"]["allOf"][1], schemas["inline_response_200"]):
			field = schema["properties"]["order_custom_data"]
			with self.subTest(example=field["example"]):
				Draft4Validator(schema).validate({"order_custom_data": field["example"]})
				for item in field["example"]:
					self.assertIsInstance(json.loads(item), dict)
				with self.assertRaises(ValidationError):
					Draft4Validator(field).validate(field["example"][0])
