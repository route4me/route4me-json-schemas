import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class AddressStatusTests(unittest.TestCase):
	def test_optional_status_accepts_null_or_text(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"Address_request.{extension}").read_text())
				Draft4Validator.check_schema(schema)
				validator = Draft4Validator(schema)
				validator.validate({})
				for status in (None, "", "delivered"):
					validator.validate({"additional_status": status})
				for status in (123, False, [], {}):
					with self.assertRaises(ValidationError):
						validator.validate({"additional_status": status})
