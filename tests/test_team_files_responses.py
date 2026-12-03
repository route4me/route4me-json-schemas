import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class TeamFileResponseTests(unittest.TestCase):
	def test_not_found_bodies_use_the_error_schema(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/team-files.json").read_text())
		responses = []
		for path in document["paths"].values():
			for operation in path.values():
				if isinstance(operation, dict) and "404" in operation.get("responses", {}):
					responses.append(operation["responses"]["404"])
		self.assertEqual(len(responses), 4)
		for response in responses:
			schema = response["content"]["application/json"]["schema"]
			validator = Draft4Validator({"components": document["components"], **schema})
			validator.validate({"status": False, "code": 404})
			for invalid in ("not found", {"status": "false"}, {"code": "404"}):
				with self.subTest(schema=schema, invalid=invalid), self.assertRaises(ValidationError):
					validator.validate(invalid)
