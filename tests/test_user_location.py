import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class UserLocationTests(unittest.TestCase):
	def test_location_array_and_nested_values(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"User_location_response.{extension}").read_text())
				Draft4Validator.check_schema(schema)
				validator = Draft4Validator(schema)
				validator.validate([])
				validator.validate([{"member_data": {"member_id": 123, "member_first_name": "Example"}, "tracking": {"position_lat": 37.7749, "position_lng": -122.4194, "custom_data": {"status": "moving"}}, "from_cache": False}])
				for invalid in ({}, [123], [{"from_cache": "true"}], [{"member_data": {"member_id": "123"}}], [{"tracking": {"position_lat": 91}}], [{"tracking": {"custom_data": {"status": 123}}}]):
					with self.assertRaises(ValidationError):
						validator.validate(invalid)
