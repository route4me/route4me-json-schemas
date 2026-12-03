import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class ActivityMemberTests(unittest.TestCase):
	def test_member_details_in_both_formats(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"Activity_response.{extension}").read_text())
				Draft4Validator.check_schema(schema)
				validator = Draft4Validator(schema)
				member = {
					"member_id": 123,
					"member_first_name": "John",
					"member_last_name": "Smith",
					"member_email": "john@example.com",
				}
				validator.validate({"activity_type": "member-created", "member": member})
				# Optional fields and empty string values remain accepted.
				validator.validate({})
				validator.validate({"member": {}})
				for field in ("member_first_name", "member_last_name", "member_email"):
					validator.validate({"member": {field: ""}})
					for invalid in (123, True, None, []):
						with self.subTest(field=field, value=invalid):
							with self.assertRaises(ValidationError):
								validator.validate({"member": {**member, field: invalid}})
				with self.assertRaises(ValidationError):
					validator.validate({"member": {**member, "member_id": "123"}})
