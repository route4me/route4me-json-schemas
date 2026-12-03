import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class TrackingLocationStepTests(unittest.TestCase):
	def test_map_matching_steps_in_both_formats(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"TrackingDeviceLocation.{extension}").read_text())
				Draft4Validator.check_schema(schema)
				validator = Draft4Validator(schema)
				for steps in ([], [{}], [{"distance": 42.5, "name": "Main Street"}]):
					validator.validate(self.response(steps))
				validator.validate({"mmd": {"matchings": [{"legs": [{}]}]}})
				validator.validate({})
				for step in (123, "turn left", True, None, []):
					with self.subTest(step=step):
						with self.assertRaises(ValidationError):
							validator.validate(self.response([{}, step]))
				with self.assertRaises(ValidationError):
					validator.validate(self.response({"distance": 42.5}))

	@staticmethod
	def response(steps):
		return {"data": [], "mmd": {"matchings": [{"legs": [{"steps": steps}]}]}}
