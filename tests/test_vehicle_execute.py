import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class VehicleExecuteTests(unittest.TestCase):
	def test_singular_vehicle_id_and_coordinates_are_required(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/vehicles.json").read_text())
		schema = document["components"]["schemas"]["VehiclesExecuteRequest"]
		Draft4Validator.check_schema(schema)
		validator = Draft4Validator(schema)
		payload = {"vehicle_id": "EE90D46C8065A65A35FE1AE9B4BE80A3", "lat": 40.73, "lng": -73.93}
		validator.validate(payload)
		for missing in payload:
			with self.subTest(missing=missing), self.assertRaises(ValidationError):
				validator.validate({key: value for key, value in payload.items() if key != missing})
		with self.assertRaises(ValidationError):
			validator.validate({"vehicle_ids": [payload["vehicle_id"]], "lat": 40.73, "lng": -73.93})
		with self.assertRaises(ValidationError):
			validator.validate(dict(payload, vehicle_id=123))
		# Vehicle searches retain their existing plural ID list.
		search = document["components"]["schemas"]["VehiclesSearchRequest"]
		Draft4Validator(search).validate({"vehicle_ids": [payload["vehicle_id"]], "lat": 40.73, "lng": -73.93})
