import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class VehicleBulkItemTests(unittest.TestCase):
	def test_bulk_update_vehicle_items(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/vehicles.json").read_text())
		parameters = document["paths"]["/vehicles/bulk/update"]["post"]["parameters"]
		schema = next(parameter["schema"] for parameter in parameters if parameter.get("name") == "vehicles")
		Draft4Validator.check_schema(schema)
		validator = Draft4Validator(schema)
		validator.validate([{"vehicle_id": "F8693EF78B67C5339FF6F490D4FC8E87", "vehicle_alias": "Delivery van"}])
		validator.validate([])
		for invalid in ([{"vehicle_id": 123}], [{}], ["vehicle"], {"vehicle_id": "example"}):
			with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
				validator.validate(invalid)
