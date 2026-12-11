import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator


ROOT = Path(__file__).resolve().parents[1]


class AddressResponseCustomConfigTests(unittest.TestCase):
	def test_response_config_in_both_formats(self):
		for extension in ("json", "dtd"):
			with self.subTest(extension=extension):
				schema = json.loads((ROOT / f"Address.{extension}").read_text(encoding="utf-8"))
				validator = Draft4Validator(schema)
				validator.validate({"route_destination_id": 123})
				validator.validate({"custom_fields_config": None, "custom_fields_config_str_json": "null"})
				validator.validate({"custom_fields_config": None, "custom_fields_config_str_json": None})
				validator.validate({"custom_fields_config": {}, "custom_fields_config_str_json": "{}"})
				errors = list(validator.iter_errors({"custom_fields_config_str_json": {}}))
				self.assertEqual([list(error.absolute_path) for error in errors], [["custom_fields_config_str_json"]])
				validator.validate({
					"custom_fields": {"Delivery instructions": "Use side entrance"},
					"custom_fields_config": None,
					"custom_fields_config_str_json": "null",
				})
				for config in ({}, {"example-key": "example-value"}):
					validator.validate({"custom_fields_config": config})
				for value, path in (([], ["custom_fields_config"]), ({"example-key": 1}, ["custom_fields_config", "example-key"])):
					with self.subTest(value=value):
						errors = list(validator.iter_errors({"custom_fields_config": value}))
						self.assertEqual([list(error.absolute_path) for error in errors], [path])
