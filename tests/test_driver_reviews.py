import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator, ValidationError


class DriverReviewTests(unittest.TestCase):
	def test_list_response_is_one_pagination_wrapper(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/driver-reviews.json").read_text())
		response = document["paths"]["/"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
		validator = Draft4Validator({"components": document["components"], **response})
		payload = {"data": [{"rating_id": "example", "rating": 4}], "simple_pagination": {"page": 1, "per_page": 10}}
		validator.validate(payload)
		with self.assertRaises(ValidationError):
			validator.validate([payload])
		with self.assertRaises(ValidationError):
			validator.validate({"data": "not a review array"})
