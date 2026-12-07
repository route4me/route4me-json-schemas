import json
from pathlib import Path
import unittest

from catalog_references import check_catalog_references, json_pointer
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
			# These published directories include legacy schemas without $schema
			# and API descriptions whose Reference Objects have checkout targets.
			published = (
				len(relative.parts) == 1 or relative.parts[0] in ("oa", "Telematics", "API5")
				or extension == "dtd" or path.with_suffix(".dtd").is_file()
			)
			if not published and '"$schema"' not in text:
				continue
			try:
				document = json.loads(text)
			except ValueError as error:
				raise ValueError(f"{relative.as_posix()}#: {error}") from error
			if published or (isinstance(document, dict) and "$schema" in document):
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
			if isinstance(document, dict) and ("openapi" in document or "swagger" in document):
				continue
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
					pointer = json_pointer(error.absolute_path)
					errors.append(f"{path}#{pointer}: {error.message}")
				if errors:
					self.fail("\n".join(errors))

	def test_all_local_references_resolve_offline(self):
		result = check_catalog_references(self.documents)
		if result.external:
			print("External references (not retrieved):\n" + "\n".join(result.external))
		if result.errors:
			self.fail("\n".join(result.errors))
