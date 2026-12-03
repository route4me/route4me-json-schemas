import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class RouteStatusTests(unittest.TestCase):
	def test_geographic_bounds_in_both_formats(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"RouteStatus.{extension}").read_text())
				Draft4Validator.check_schema(schema)
				validator = Draft4Validator(schema)
				for longitude in (-180, -122.4194, 0, 151.2093, 180):
					validator.validate({"route_id": "example", "lat": 37.7749, "lng": longitude})
				for latitude in (-90, 90):
					validator.validate({"lat": latitude, "lng": 180})
				for invalid in ({"lng": -180.01}, {"lng": 180.01}, {"lat": -90.01}, {"lat": 90.01}, {"lng": "180"}):
					with self.assertRaises(ValidationError):
						validator.validate(invalid)
