import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class AddressBookErrorTests(unittest.TestCase):
	def test_list_validation_error_payload(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/address-book.json").read_text())
		schema = document["paths"]["/addresses/index/all"]["get"]["responses"]["406"]["content"]["application/json"]["schema"]
		validator = Draft4Validator({"components": document["components"], **schema})
		validator.validate({"status": False, "code": 406, "exit_code": 1})
		for invalid in ("validation failed", {"status": "false"}, {"code": "406"}):
			with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
				validator.validate(invalid)
