"""Check catalog references against loaded checkout documents, without retrieval."""

from dataclasses import dataclass, field
import re
from urllib.parse import quote, unquote, urldefrag, urljoin, urlsplit


RAW_BASE = "https://raw.githubusercontent.com/route4me/route4me-json-schemas/master/"
# The old repository name redirects to this repository. These are checkout
# aliases only; accepting an alias does not assert that its URL serves JSON.
CATALOG_BASES = (
	RAW_BASE,
	"https://raw.githubusercontent.com/route4me/json-schemas/master/",
	"https://github.com/route4me/route4me-json-schemas/blob/master/",
	"https://github.com/route4me/json-schemas/blob/master/",
)


def json_pointer(parts):
	"""Format a document location as an RFC 6901 JSON Pointer (without '#')."""
	return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def _canonical_uri(uri):
	for base in CATALOG_BASES:
		if uri.startswith(base):
			return RAW_BASE + uri[len(base):]
	return uri


def _pointer_target(document, fragment):
	fragment = unquote(fragment, errors="strict")
	if not fragment:
		return document
	if not fragment.startswith("/"):
		raise ValueError("unknown named fragment")
	current = document
	for encoded in fragment[1:].split("/"):
		if re.search(r"~(?:[^01]|$)", encoded):
			raise ValueError("invalid JSON Pointer escape")
		token = encoded.replace("~1", "/").replace("~0", "~")
		if isinstance(current, dict) and token in current:
			current = current[token]
		elif isinstance(current, list) and re.fullmatch(r"0|[1-9][0-9]*", token):
			index = int(token)
			if index >= len(current):
				raise ValueError("array index is out of range")
			current = current[index]
		else:
			raise ValueError(f"JSON Pointer token {token!r} does not exist")
	return current


@dataclass
class ReferenceCheckResult:
	errors: list[str] = field(default_factory=list)
	external: list[str] = field(default_factory=list)


def check_catalog_references(documents):
	"""Check references in a mapping of checkout-relative POSIX paths to JSON.

	JSON Schema children are visited by keyword so example/default instance data
	is not mistaken for a schema. OpenAPI Reference Objects are also checked.
	References are inspected once, never followed recursively or fetched.
	Unregistered external resources are reported separately from broken local
	targets. A declared external id can still resolve to a loaded local resource.
	"""
	result = ReferenceCheckResult()
	resources = {RAW_BASE + quote(str(path), safe="/"): value for path, value in documents.items()}
	references = []

	def add_reference(node, path, location, scope, schema):
		if "$ref" not in node:
			return
		label = f"{path}#{json_pointer((*location, '$ref'))}"
		if not isinstance(node["$ref"], str):
			result.errors.append(f"{label}: reference must be a string")
		else:
			references.append((label, node["$ref"], scope, schema))

	def schema_children(node):
		for key in ("properties", "patternProperties", "definitions", "$defs", "dependentSchemas"):
			if isinstance(node.get(key), dict):
				for name, child in node[key].items():
					yield (key, name), child
		for key in ("additionalProperties", "additionalItems", "contains", "not", "propertyNames", "if", "then", "else", "unevaluatedItems", "unevaluatedProperties", "contentSchema"):
			if key in node:
				yield (key,), node[key]
		for key in ("allOf", "anyOf", "oneOf", "prefixItems"):
			if isinstance(node.get(key), list):
				for index, child in enumerate(node[key]):
					yield (key, index), child
		if isinstance(node.get("items"), list):
			for index, child in enumerate(node["items"]):
				yield ("items", index), child
		elif "items" in node:
			yield ("items",), node["items"]
		if isinstance(node.get("dependencies"), dict):
			for name, child in node["dependencies"].items():
				if isinstance(child, (dict, bool)):
					yield ("dependencies", name), child
		# The published OA schemas use this legacy schema-composition extension.
		for key in ("merge", "$merge"):
			if isinstance(node.get(key), dict):
				for name in ("source", "with"):
					if name in node[key]:
						yield (key, name), node[key][name]

	def walk_schema(node, path, location, scope, dialect="draft4"):
		if not isinstance(node, dict):
			return
		if isinstance(node.get("$schema"), str):
			dialect = "draft4" if "draft-04" in node["$schema"] else "modern"
		id_key = "id" if dialect == "draft4" else "$id"
		if dialect != "openapi3" and isinstance(node.get(id_key), str):
			scope = _canonical_uri(urljoin(scope, node[id_key]))
			# Physical document locations retain priority when paired JSON/DTD
			# files advertise the same id. Nested ids still register resources.
			resources.setdefault(scope, node)
		if dialect == "modern" and isinstance(node.get("$anchor"), str):
			resources.setdefault(urldefrag(scope)[0] + "#" + node["$anchor"], node)
		add_reference(node, path, location, scope, True)
		for suffix, child in schema_children(node):
			walk_schema(child, path, (*location, *suffix), scope, dialect)

	def walk_openapi(node, path, location, scope, modern, named_examples):
		if isinstance(node, list):
			for index, child in enumerate(node):
				walk_openapi(child, path, (*location, index), scope, modern, named_examples)
		elif isinstance(node, dict):
			add_reference(node, path, location, scope, False)
			for key, child in node.items():
				if key.startswith("x-") or key in ("example", "default", "enum", "const", "value"):
					continue
				if key == "schema":
					walk_schema(child, path, (*location, key), scope, "modern" if modern else "openapi3")
				elif (location == ("components",) and key == "schemas") or (not location and key == "definitions"):
					if isinstance(child, dict):
						for name, schema in child.items():
							walk_schema(schema, path, (*location, key, name), scope, "modern" if modern else "openapi3")
				elif key == "examples":
					# Named OpenAPI examples may be Reference Objects; their inline
					# values are arbitrary data and must never be walked as schemas.
					# Swagger 2 examples are media-type maps of instance data.
					if named_examples and isinstance(child, dict):
						for name, example in child.items():
							if isinstance(example, dict) and "$ref" in example:
								add_reference(example, path, (*location, key, name), scope, False)
				elif key in ("paths", "responses", "headers", "links", "callbacks", "content", "encoding", "parameters", "requestBodies", "securitySchemes", "pathItems") and isinstance(child, dict):
					# Map labels are names, not object fields. For example a
					# default response or a component named 'example' still
					# contains Reference Objects that must be checked.
					for name, entry in child.items():
						walk_openapi(entry, path, (*location, key, name), scope, modern, named_examples)
				else:
					walk_openapi(child, path, (*location, key), scope, modern, named_examples)

	for path, document in sorted(documents.items()):
		scope = RAW_BASE + quote(str(path), safe="/")
		if isinstance(document, dict) and ("openapi" in document or "swagger" in document):
			walk_openapi(document, str(path), (), scope, str(document.get("openapi", "")).startswith("3.1"), "openapi" in document)
		else:
			walk_schema(document, str(path), (), scope)

	for label, reference, scope, schema in references:
		uri = _canonical_uri(urljoin(scope, reference))
		resource_uri, fragment = urldefrag(uri)
		reference_parts = urlsplit(reference)
		local_relative = scope.startswith(RAW_BASE) and not (reference_parts.scheme or reference_parts.netloc)
		if uri in resources:
			target = resources[uri]
		elif resource_uri in resources:
			try:
				target = _pointer_target(resources[resource_uri], fragment)
			except (ValueError, UnicodeError) as error:
				result.errors.append(f"{label}: unresolved fragment in {reference!r}: {error}")
				continue
		elif resource_uri.startswith(RAW_BASE) or _canonical_uri(reference).startswith(RAW_BASE) or local_relative:
			result.errors.append(f"{label}: missing catalog document for {reference!r} ({resource_uri})")
			continue
		else:
			result.external.append(f"{label}: external reference {reference!r} ({uri})")
			continue
		if not isinstance(target, dict) and not (schema and isinstance(target, bool)):
			result.errors.append(f"{label}: reference {reference!r} targets a non-schema value" if schema else f"{label}: reference {reference!r} must target an object")
	return result
