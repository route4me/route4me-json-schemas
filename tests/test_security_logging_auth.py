import json
from pathlib import Path
import unittest
from urllib.parse import parse_qs, urlencode


class SecurityLoggingAuthenticationTests(unittest.TestCase):
	def test_log_list_authentication_can_build_an_api_key_query(self):
		document = json.loads((Path(__file__).resolve().parents[1] / "API5/security-logging.json").read_text())
		requirements = document["paths"]["/logs"]["get"]["security"]
		self.assertTrue(requirements)
		for requirement in requirements:
			for name, scopes in requirement.items():
				scheme = document["components"]["securitySchemes"][name]
				self.assertEqual(scopes, [])
				self.assertEqual(scheme["type"], "apiKey")
				self.assertEqual(scheme["in"], "query")
				query = urlencode({scheme["name"]: "offline-test-key"})
				self.assertEqual(parse_qs(query), {"api_key": ["offline-test-key"]})
