import unittest
from unittest.mock import patch

from catalog_references import RAW_BASE, check_catalog_references, json_pointer


class CatalogReferenceTests(unittest.TestCase):
	def test_pointer_formatting_escapes_names_and_handles_root(self):
		self.assertEqual(json_pointer(()), "")
		self.assertEqual(json_pointer(("properties", "a/b~c", "", 0)), "/properties/a~1b~0c//0")

	def test_nested_relative_raw_and_recursive_references_stay_offline(self):
		documents = {
			"root.dtd": {"id": "root.dtd", "properties": {"node": {"$ref": "nested/node.json"}}},
			"nested/node.json": {
				"properties": {
					"parent": {"$ref": "../root.dtd"},
					"next": {"$ref": "#"},
					"value": {"$ref": RAW_BASE + "value.json#/definitions/value"},
				},
			},
			"value.json": {"definitions": {"value": {"type": "string"}}},
		}
		with patch("urllib.request.urlopen", side_effect=AssertionError("network access")):
			result = check_catalog_references(documents)
		self.assertEqual(result.errors, [])
		self.assertEqual(result.external, [])

	def test_pointer_decodes_slashes_tildes_percent_encoding_and_array_indexes(self):
		document = {
			"definitions": {
				"a/b~c": {"type": "string"},
				"": {"type": "null"},
				"space name": {"type": "number"},
				"~1": {"type": "object"},
			},
			"allOf": [{"type": "object"}],
			"properties": {
				"escaped": {"$ref": "#/definitions/a~1b~0c"},
				"empty": {"$ref": "#/definitions/"},
				"space": {"$ref": "#/definitions/space%20name"},
				"literal": {"$ref": "#/definitions/~01"},
				"array": {"$ref": "#/allOf/0"},
			},
		}
		self.assertEqual(check_catalog_references({"root.json": document}).errors, [])

	def test_missing_document_reports_the_source_location_and_target(self):
		result = check_catalog_references({"oa/root.json": {"properties": {"a/b": {"$ref": "missing.json"}}}})
		self.assertEqual(len(result.errors), 1)
		self.assertIn("oa/root.json#/properties/a~1b/$ref", result.errors[0])
		self.assertIn("missing catalog document", result.errors[0])
		self.assertIn(RAW_BASE + "oa/missing.json", result.errors[0])
		self.assertEqual(result.external, [])

	def test_missing_fragment_in_existing_document_is_an_error(self):
		result = check_catalog_references({
			"root.json": {"$ref": "target.json#/definitions/missing"},
			"target.json": {"definitions": {"present": {}}},
		})
		self.assertEqual(len(result.errors), 1)
		self.assertIn("unresolved fragment", result.errors[0])
		self.assertIn("target.json#/definitions/missing", result.errors[0])

	def test_relative_paths_cannot_escape_the_catalog_as_external_references(self):
		for reference in ("../../../Missing.json", "/Missing.json"):
			with self.subTest(reference=reference):
				result = check_catalog_references({"oa/root.json": {"$ref": reference}})
				self.assertEqual(len(result.errors), 1)
				self.assertIn("missing catalog document", result.errors[0])
				self.assertEqual(result.external, [])

	def test_invalid_pointer_tokens_and_scalar_targets_fail(self):
		for reference in ("#/allOf/01", "#/allOf/-", "#/allOf/-1", "#/allOf/1", "#/definitions/a~2b", "#/title", "#unknown"):
			with self.subTest(reference=reference):
				result = check_catalog_references({"root.json": {
					"title": "annotation",
					"definitions": {"a~2b": {}},
					"allOf": [{}],
					"$ref": reference,
				}})
				self.assertEqual(len(result.errors), 1)

	def test_draft4_id_scopes_and_named_fragments(self):
		result = check_catalog_references({
			"root.dtd": {
				"id": "root.dtd",
				"definitions": {
					"child": {"id": "nested/child.dtd", "properties": {"value": {"$ref": "value.dtd"}}},
					"named": {"id": "#named", "type": "string"},
				},
				"properties": {"child": {"$ref": "nested/child.dtd"}, "named": {"$ref": "#named"}},
			},
			"nested/value.dtd": {"type": "integer"},
		})
		self.assertEqual(result.errors, [])
		self.assertEqual(result.external, [])

	def test_modern_nested_ids_reset_the_pointer_resource(self):
		result = check_catalog_references({"root.json": {
			"$schema": "https://json-schema.org/draft/2020-12/schema",
			"$id": "https://schemas.example.test/root",
			"$defs": {"child": {
				"$id": "child",
				"$defs": {"value": {"$anchor": "value", "type": "string"}},
				"properties": {"value": {"$ref": "#/$defs/value"}, "named": {"$ref": "#value"}},
			}},
			"properties": {"child": {"$ref": "child"}},
		}})
		self.assertEqual(result.errors, [])
		self.assertEqual(result.external, [])

	def test_defs_are_checked_in_legacy_schemas_too(self):
		result = check_catalog_references({"Route.dtd": {
			"$schema": "http://json-schema.org/draft-04/schema#",
			"$defs": {"stats": {"properties": {"value": {"$ref": "missing.dtd"}}}},
			"properties": {"stats": {"$ref": "#/$defs/stats"}},
		}})
		self.assertEqual(len(result.errors), 1)
		self.assertIn("Route.dtd#/$defs/stats/properties/value/$ref", result.errors[0])

	def test_legacy_repository_aliases_and_merge_children(self):
		result = check_catalog_references({
			"oa/route.dtd": {"merge": {
				"source": {"$ref": "https://github.com/route4me/json-schemas/blob/master/Route.dtd"},
				"with": {"properties": {"vehicle": {"$ref": "vehicle.dtd"}}},
			}},
			"Route.dtd": {"properties": {"route_id": {"type": "string"}}},
			"oa/vehicle.dtd": {},
		})
		self.assertEqual(result.errors, [])
		self.assertEqual(result.external, [])

	def test_external_references_are_reported_without_retrieval(self):
		with patch("urllib.request.urlopen", side_effect=AssertionError("network access")):
			result = check_catalog_references({"root.json": {"$ref": "https://example.test/schema.json#/missing"}})
		self.assertEqual(result.errors, [])
		self.assertEqual(len(result.external), 1)
		self.assertIn("root.json#/$ref", result.external[0])

	def test_schema_annotations_are_data_but_properties_named_example_are_schemas(self):
		document = {
			"example": {"$ref": "ignored-example.json"},
			"examples": [{"$ref": "ignored-examples.json"}],
			"default": {"$ref": "ignored-default.json"},
			"enum": [{"$ref": "ignored-enum.json"}],
			"properties": {
				"example": {"$ref": "real.json"},
				"id": {"type": "string"},
			},
		}
		self.assertEqual(check_catalog_references({"root.json": document, "real.json": {}}).errors, [])
		result = check_catalog_references({"root.json": document})
		self.assertEqual(len(result.errors), 1)
		self.assertIn("/properties/example/$ref", result.errors[0])

	def test_openapi_references_and_named_examples_ignore_inline_instance_values(self):
		document = {
			"openapi": "3.0.2",
			"paths": {"/items": {"get": {"responses": {"200": {"$ref": "#/components/responses/Success"}}}}},
			"components": {
				"responses": {"Success": {"description": "Success", "content": {"application/json": {
					"schema": {"$ref": "#/components/schemas/Item"},
					"examples": {"named": {"$ref": "#/components/examples/Item"}, "inline": {"value": {"$ref": "ignore.json"}}},
				}}}},
				"schemas": {"Item": {"type": "object", "example": {"$ref": "ignore.json"}}},
				"examples": {"Item": {"value": {"$ref": "ignore.json"}}},
			},
		}
		self.assertEqual(check_catalog_references({"API5/items.json": document}).errors, [])
		del document["components"]["examples"]["Item"]
		result = check_catalog_references({"API5/items.json": document})
		self.assertEqual(len(result.errors), 1)
		self.assertIn("examples/named/$ref", result.errors[0])

	def test_missing_reference_string_is_reported(self):
		result = check_catalog_references({"root.json": {"$ref": 42}})
		self.assertEqual(result.errors, ["root.json#/$ref: reference must be a string"])

	def test_swagger_response_examples_are_instance_data(self):
		result = check_catalog_references({"swagger.json": {
			"swagger": "2.0",
			"paths": {"/items": {"get": {"responses": {"200": {
				"schema": {"$ref": "#/definitions/Item"},
				"examples": {"application/json": {"$ref": "not-a-schema.json"}},
			}}}}},
			"definitions": {"Item": {"type": "object"}},
		}})
		self.assertEqual(result.errors, [])
		self.assertEqual(result.external, [])

	def test_openapi_map_labels_do_not_hide_references(self):
		result = check_catalog_references({"API5/items.json": {
			"openapi": "3.0.2",
			"paths": {"/items": {"get": {"responses": {"default": {"$ref": "#/components/responses/example"}}}}},
			"components": {"responses": {"example": {"$ref": "missing.json"}}},
		}})
		self.assertEqual(len(result.errors), 1)
		self.assertIn("/components/responses/example/$ref", result.errors[0])
