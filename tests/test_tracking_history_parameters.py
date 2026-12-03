import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


ROOT = Path(__file__).resolve().parents[1]


class TrackingHistoryParameterTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.document = json.loads((ROOT / "API5/tracking-history.json").read_text())

	def test_epoch_parameters_for_both_export_operations(self):
		for endpoint in ("/export", "/async-export"):
			parameters = self.document["paths"][endpoint]["get"]["parameters"]
			by_name = {parameter["name"]: parameter for parameter in parameters}
			for name in ("start_date", "end_date"):
				with self.subTest(endpoint=endpoint, parameter=name):
					self.assert_epoch_parameter(by_name[name])
			# The adjacent flags remain booleans.
			for name in ("last_position", "show_cd", "show_mmd"):
				with self.subTest(endpoint=endpoint, parameter=name):
					validator = Draft4Validator(by_name[name]["schema"])
					validator.validate(True)
					validator.validate(False)
					with self.assertRaises(ValidationError):
						validator.validate(1580361307)

	def test_reusable_epoch_parameters(self):
		for name in ("startDateParam", "endDateParam"):
			with self.subTest(parameter=name):
				self.assert_epoch_parameter(self.document["components"]["parameters"][name])

	def assert_epoch_parameter(self, parameter):
		self.assertFalse(parameter["required"])
		Draft4Validator.check_schema(parameter["schema"])
		validator = Draft4Validator(parameter["schema"])
		for timestamp in (0, 1580361307, 2147483648):
			validator.validate(timestamp)
		for invalid in (True, False, "1580361307", 1580361307.5, None):
			with self.subTest(value=invalid):
				with self.assertRaises(ValidationError):
					validator.validate(invalid)
