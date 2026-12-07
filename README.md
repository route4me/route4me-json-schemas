# json-schemas

[![Schema regressions](https://github.com/route4me/route4me-json-schemas/actions/workflows/schema-regressions.yml/badge.svg?branch=master)](https://github.com/route4me/route4me-json-schemas/actions/workflows/schema-regressions.yml)

JSON schemas for Route4Me object types.

## Validate against a pinned revision

Record the full Git commit your SDK supports and use that checkout for both the entry schema and its referenced documents. Some Draft 4 schemas use URLs containing `/master/` as identifiers. Register the local documents under those identifiers so validation uses the same revision throughout.

For example, check out this snapshot in a fresh directory:

```sh
git clone --no-checkout https://github.com/route4me/route4me-json-schemas.git
cd route4me-json-schemas
git checkout --detach bfb29fb44dc6ea6fc45929afb719d329cf6a7fb1
```

The following Python example validates an orders response offline, including the custom fields on each order. Run it from the checkout root with the dependencies in `tests/requirements.txt` installed. These three `.dtd` files contain Draft 4 JSON schemas.

```pycon
>>> import json
>>> from pathlib import Path
>>> from jsonschema import Draft4Validator
>>> from referencing import Registry, Resource
>>> def load_schema(name):
...     return json.loads(Path(name).read_text(encoding="utf-8"))
...
>>> registry = Registry()
>>> for name in ("Order_response.dtd", "Order_custom_field.dtd"):
...     schema = load_schema(name)
...     registry = registry.with_resource(schema["id"], Resource.from_contents(schema))
...
>>> validator = Draft4Validator(load_schema("Orders_response.dtd"), registry=registry)
>>> field = {"order_custom_field_id": 7}
>>> response = {"results": [{"order_id": 123, "custom_user_fields": [field]}]}
>>> validator.is_valid(response)
True
>>> field["order_custom_field_id"] = "invalid"
>>> [list(error.absolute_path) for error in validator.iter_errors(response)]
[['results', 0, 'custom_user_fields', 0, 'order_custom_field_id']]

```

## Codestyle

Please, use decent text editor and our `.editorconfig` - it will help you to follow conventions ([see HOW](http://editorconfig.org/#download)).

### Rules

* indentation: `tabs`
* quotes: `"` (double)

-------------------
