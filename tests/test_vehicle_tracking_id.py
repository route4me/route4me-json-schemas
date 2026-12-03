import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class VehicleTrackingIdTests(unittest.TestCase):
	def test_tracking_uses_the_shared_string_id(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/vehicles.json").read_text())
		parameter = document["paths"]["/vehicles/{Id}/track"]["get"]["parameters"][0]
		self.assertEqual(parameter, {"$ref": "#/components/parameters/idParam"})
		resolved = document["components"]["parameters"]["idParam"]
		self.assertEqual(resolved["name"], "Id")
		self.assertEqual(resolved["in"], "path")
		self.assertTrue(resolved["required"])
		validator = Draft4Validator(resolved["schema"])
		validator.validate("EE90D46C8065A65A35FE1AE9B4BE80A3")
		with self.assertRaises(ValidationError):
			validator.validate(123)
