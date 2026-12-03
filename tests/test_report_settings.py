import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT4


ROOT = Path(__file__).resolve().parents[1]


class ReportSettingsTests(unittest.TestCase):
	def test_create_and_get_responses(self):
		registry = Registry()
		for extension in ("json", "dtd"):
			settings = json.loads((ROOT / f"oa/Report_settings.{extension}").read_text())
			registry = registry.with_resource(settings["id"], Resource.from_contents(settings, default_specification=DRAFT4))
		for operation in ("create", "get"):
			for extension in ("json", "dtd"):
				with self.subTest(operation=operation, extension=extension):
					schema = json.loads((ROOT / f"oa/Report_settings_{operation}_response.{extension}").read_text())
					Draft4Validator.check_schema(schema)
					validator = Draft4Validator(schema, registry=registry)
					payload = {"created_at": 1580361307, "description": "Weekly report", "report_settings": {"ID": "example"}, "settings": {"cost_per_accident": 100}, "settings_id": "example", "user_id": "123"}
					validator.validate(payload)
					validator.validate({})
					with self.assertRaises(ValidationError):
						validator.validate(dict(payload, description=123))
					with self.assertRaises(ValidationError):
						validator.validate(dict(payload, settings={"cost_per_accident": "invalid"}))
