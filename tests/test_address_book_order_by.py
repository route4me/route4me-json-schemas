import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class AddressBookOrderByTests(unittest.TestCase):
	def test_documented_sort_criteria_validate(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/address-book.json").read_text())
		schema = document["components"]["schemas"]["OrderBy"]
		validator = Draft4Validator(schema)
		validator.validate(schema["example"])
		validator.validate([["address_1", "desc"]])
		validator.validate([])
		for invalid in (["address_1", "desc"], [["address_1", 1]], [None], "address_1"):
			with self.subTest(invalid=invalid), self.assertRaises(ValidationError):
				validator.validate(invalid)
