import json
from pathlib import Path
import unittest

from jsonschema import Draft4Validator
from jsonschema.validators import validator_for
from jsonschema_specifications import REGISTRY as METASCHEMAS


ROOT = Path(__file__).resolve().parents[1]
DRAFT4 = Draft4Validator.META_SCHEMA["id"]


def load_catalog(root):
	documents = {}
	for extension in ("json", "dtd"):
		for path in sorted(root.rglob(f"*.{extension}")):
			relative = path.relative_to(root)
			if any(part.startswith(".") for part in relative.parts):
				continue
			text = path.read_text(encoding="utf-8-sig")
			# Legacy root, OA and Telematics schemas can omit the dialect.
			in_catalog = len(relative.parts) == 1 or relative.parts[0] in ("oa", "Telematics")
			if extension == "json" and not in_catalog and '"$schema"' not in text and not path.with_suffix(".dtd").is_file():
				continue
			try:
				document = json.loads(text)
			except ValueError as error:
				raise ValueError(f"{relative.as_posix()}#: {error}") from error
			if isinstance(document, dict) and ("swagger" in document or "openapi" in document):
				continue
			if in_catalog or extension == "dtd" or path.with_suffix(".dtd").is_file() or (isinstance(document, dict) and "$schema" in document):
				documents[relative.as_posix()] = document
	return documents


def dialect_for(path, document, catalog):
	if isinstance(document, dict) and "$schema" in document:
		return document["$schema"]
	companion = Path(path).with_suffix(".dtd" if path.endswith(".json") else ".json")
	other = catalog.get(companion.as_posix())
	return other.get("$schema", DRAFT4) if isinstance(other, dict) else DRAFT4


class SchemaCatalogTests(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		cls.documents = load_catalog(ROOT)

	def test_published_schemas_match_their_metaschemas(self):
		self.assertTrue(self.documents, "No published schemas found")
		metaschemas = {}
		for path, document in self.documents.items():
			with self.subTest(artifact=path):
				dialect = dialect_for(path, document, self.documents)
				self.assertIsInstance(dialect, str, f"{path}#/$schema: expected a dialect URI")
				if dialect not in metaschemas:
					validator = validator_for({"$schema": dialect}, default=None)
					self.assertIsNotNone(validator, f"{path}#/$schema: unknown dialect {dialect!r}")
					metaschemas[dialect] = validator(
						validator.META_SCHEMA, registry=METASCHEMAS, format_checker=validator.FORMAT_CHECKER,
					)
				errors = []
				for error in metaschemas[dialect].iter_errors(document):
					pointer = "".join("/" + str(key).replace("~", "~0").replace("/", "~1") for key in error.absolute_path)
					errors.append(f"{path}#{pointer}: {error.message}")
				self.assertFalse(errors, "\n".join(errors))
