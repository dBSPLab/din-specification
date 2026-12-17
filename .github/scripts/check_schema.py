#!/usr/bin/env python3
"""Consistency checks for the DIN specification schemas.

Usage: python3 check_schema.py options.schema.json [results.schema.json]

Checks on options.schema.json only (results.schema.json has a fixed set of
required fields, so its "required" list is not tied to defaults):
  1. Every property WITHOUT a "default" is listed in "required".
  2. No property WITH a "default" is listed in "required".

Checks on each schema file:
  3. Every name in "required" exists in "properties".
  4. "$id" ends with "/<version>/<file name>", where <version> is the "const"
     of the schema's own "version" property.

Cross-checks, when both options.schema.json and results.schema.json are given:
  5. Both "$id"s are in the same directory (i.e. the same version folder).
  6. Both "version" constants are equal.
  7. The "$ref" of results.properties.options equals the "$id" of options.

Exit code 0 = all good, 1 = problems found. Standard library only.
"""
import json
import os
import sys

OPTIONS = "options.schema.json"
RESULTS = "results.schema.json"


def check_file(path, schema, errors):
    name = os.path.basename(path)
    props = schema.get("properties", {})
    required = set(schema.get("required", []))

    def err(msg):
        errors.append(f"{name}: {msg}")

    if name == OPTIONS:
        for prop, definition in props.items():
            has_default = "default" in definition
            if not has_default and prop not in required:
                err(f"'{prop}' has no default but is not in 'required'")
            if has_default and prop in required:
                err(f"'{prop}' has a default but is listed in 'required'")

    for prop in sorted(required - props.keys()):
        err(f"'{prop}' is in 'required' but not defined in 'properties'")

    version = props.get("version", {}).get("const")
    schema_id = schema.get("$id", "")
    if version is None:
        err("'version' property has no 'const'")
    elif not schema_id.endswith(f"/{version}/{name}"):
        err(f"$id ({schema_id or 'missing'}) should end with /{version}/{name}")


def check_cross(schemas, errors):
    opt, res = schemas[OPTIONS], schemas[RESULTS]

    opt_id, res_id = opt.get("$id", ""), res.get("$id", "")
    if opt_id.rpartition("/")[0] != res_id.rpartition("/")[0]:
        errors.append(
            f"$id mismatch: the two schemas are not in the same folder "
            f"({opt_id or 'missing'} vs {res_id or 'missing'})"
        )

    opt_version = opt.get("properties", {}).get("version", {}).get("const")
    res_version = res.get("properties", {}).get("version", {}).get("const")
    if opt_version != res_version:
        errors.append(
            f"version mismatch: options is {opt_version!r}, results is {res_version!r}"
        )

    ref = res.get("properties", {}).get("options", {}).get("$ref")
    if ref is None:
        errors.append(f"{RESULTS}: properties.options has no '$ref'")
    elif ref != opt_id:
        errors.append(
            f"{RESULTS}: properties.options.$ref ({ref}) does not equal "
            f"the $id of {OPTIONS} ({opt_id or 'missing'})"
        )


def main():
    paths = sys.argv[1:]
    if not paths:
        sys.exit(__doc__)

    schemas, errors = {}, []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            schema = json.load(f)
        schemas[os.path.basename(path)] = schema
        check_file(path, schema, errors)

    cross = OPTIONS in schemas and RESULTS in schemas
    if cross:
        check_cross(schemas, errors)

    if errors:
        print(f"{len(errors)} problem(s):")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)

    print(f"OK: {', '.join(schemas)}" + ("" if cross else " (cross-checks skipped: need both files)"))


if __name__ == "__main__":
    main()
