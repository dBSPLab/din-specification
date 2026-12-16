#!/usr/bin/env python3
"""Consistency checks for options.schema.json.

1. Every property WITHOUT a "default" must be listed in "required".
2. No property WITH a "default" may be listed in "required".
3. Every name in "required" must exist in "properties".
4. The version in "$id" (.../<version>/options.schema.json) must equal the
   "version" const.

Exit code 0 = all good, 1 = problems found. Standard library only.
"""

import json
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "options.schema.json"

with open(PATH, encoding="utf-8") as f:
    schema = json.load(f)

props = schema.get("properties", {})
required = set(schema.get("required", []))
errors = []

for name, definition in props.items():
    has_default = "default" in definition
    if not has_default and name not in required:
        errors.append(f"'{name}' has no default but is not in 'required'")
    if has_default and name in required:
        errors.append(f"'{name}' has a default but is listed in 'required'")

for name in sorted(required - props.keys()):
    errors.append(f"'{name}' is in 'required' but not defined in 'properties'")

version = props.get("version", {}).get("const")
schema_id = schema.get("$id", "")
if version is None:
    errors.append("'version' property has no 'const'")
elif f"/{version}/" not in schema_id:
    errors.append(f"$id ({schema_id}) does not contain /{version}/")

if errors:
    print(f"{PATH}: {len(errors)} problem(s):")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)

print(f"{PATH}: OK ({len(props)} properties, {len(required)} required)")
