import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class MemberConfigurationTests(unittest.TestCase):
	def test_configuration_records_in_both_formats(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"Member_configuration_response.{extension}").read_text())
				Draft4Validator.check_schema(schema)
				validator = Draft4Validator(schema)
				record = {
					"member_id": "123",
					"config_key": "language",
					"config_value": "en",
					"is_hidden_value": False,
					"can_unhide_value": True,
				}
				validator.validate({"result": "OK", "data": [record]})
				# Empty, optional, and additional fields retain their existing behavior.
				for data in ([], [{}], [{"future_field": "value"}]):
					validator.validate({"result": "OK", "data": data})
				validator.validate({})
				invalid_fields = {
					"member_id": 123,
					"config_key": 123,
					"config_value": 123,
					"is_hidden_value": "false",
					"can_unhide_value": 1,
				}
				for field, value in invalid_fields.items():
					with self.subTest(field=field):
						with self.assertRaises(ValidationError):
							validator.validate({"result": "OK", "data": [{**record, field: value}]})
				for item in (123, "record", True, None, []):
					with self.subTest(item=item):
						with self.assertRaises(ValidationError):
							validator.validate({"result": "OK", "data": [record, item]})

