import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


def unique_keys(pairs):
	result = {}
	for key, value in pairs:
		if key in result:
			raise ValueError(f"Duplicate JSON key: {key}")
		result[key] = value
	return result


class AddressRequestTests(unittest.TestCase):
	def test_destination_custom_field_values_without_configuration(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"Address_request.{extension}").read_text())
				validator = Draft4Validator(schema)
				for fields in ({"Door": "North entrance"}, {}, ["legacy value"], []):
					validator.validate({"custom_fields": fields})
				for fields, path in (({"Door": 7}, ["custom_fields", "Door"]), ([7], ["custom_fields", 0])):
					with self.assertRaises(ValidationError) as error:
						validator.validate({"custom_fields": fields})
					self.assertEqual(list(error.exception.absolute_path), path)

	def test_strict_decoding_and_driver_skills(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"Address_request.{extension}").read_text(), object_pairs_hook=unique_keys)
				Draft4Validator.check_schema(schema)
				validator = Draft4Validator(schema)
				for skills in ([], ["lift", "refrigeration"]):
					validator.validate({"required_skills": skills})
				for skills in ("lift", [123], [None]):
					with self.assertRaises(ValidationError):
						validator.validate({"required_skills": skills})
