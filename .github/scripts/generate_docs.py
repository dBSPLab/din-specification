#!/usr/bin/env python3
"""Generate a reference page from one of the DIN schemas.

Usage: python3 generate_docs.py <schema.json> [output.md | output.html]

Writes Markdown to stdout when no output file is given. An output name ending
in .html produces a standalone page (needs the 'markdown' package).
Nested objects (and objects inside arrays) are rendered as nested lists.
A "$ref" to a sibling schema (X.schema.json) links to that schema's
reference page (X.html), which is where the Pages workflow puts it.
"""
import json
import sys


def esc(text):
    """Flatten text to a single line."""
    return str(text).replace("\n", " ")


def ref_link(ref):
    """Markdown link to the reference page of a sibling schema."""
    filename = ref.rsplit("/", 1)[-1]
    stem = filename.removesuffix(".schema.json")
    return f"[{stem.capitalize()}]({stem}.html) ([schema]({ref}))"


def fmt_type(d):
    if "$ref" in d:
        return f"`object`, as defined by {ref_link(d['$ref'])}"
    if "const" in d:
        return f"`{json.dumps(d['const'])}`"
    if "enum" in d:
        return " | ".join(f"`{json.dumps(v)}`" for v in d["enum"])
    if "anyOf" in d:
        return " or ".join(fmt_type(s) for s in d["anyOf"])
    extras = []
    if "minimum" in d:
        extras.append(f"≥ {d['minimum']}")
    if "exclusiveMinimum" in d:
        extras.append(f"> {d['exclusiveMinimum']}")
    if "maximum" in d:
        extras.append(f"≤ {d['maximum']}")
    if "exclusiveMaximum" in d:
        extras.append(f"< {d['exclusiveMaximum']}")
    if "pattern" in d:
        extras.append(f"pattern `{esc(d['pattern'])}`")
    t = d.get("type", "any")
    if isinstance(t, list):
        out = " or ".join(f"`{x}`" for x in t)
    else:
        out = f"`{t}`"
    if t == "array" and isinstance(d.get("items"), dict):
        items = d["items"]
        if items.get("type") == "object" and "properties" in items:
            out += " of `object`"
        else:
            out += f" of {fmt_type(items)}"
    if extras:
        out += " (" + ", ".join(extras) + ")"
    return out


def fmt_default(d):
    return f"`{json.dumps(d['default'])}`"


def fmt_description(d):
    text = esc(d.get("description", ""))
    if "examples" in d:
        ex = ", ".join(f"`{json.dumps(e)}`" for e in d["examples"])
        text += f" Examples: {ex}."
    return text


def nested(d):
    """Return (label, subschema) when d has child fields to list, else None."""
    if d.get("type") == "object" and "properties" in d:
        return "Fields:", d
    items = d.get("items")
    if d.get("type") == "array" and isinstance(items, dict) and "properties" in items:
        return "Each item has the fields:", items
    return None


def render_props(props, required, level=0):
    """Render properties as a (nested) Markdown list."""
    pad = " " * (4 * level)
    lines = []
    for name, d in props.items():
        req = " *(required)*" if name in required else ""
        lines.append(f"{pad}- **`{name}`**{req}")
        lines.append(f"{pad}    - Type: {fmt_type(d)}")
        if "default" in d:
            lines.append(f"{pad}    - Default: {fmt_default(d)}")
        desc = fmt_description(d)
        if desc:
            lines.append(f"{pad}    - {desc}")
        child = nested(d)
        if child:
            label, sub = child
            lines.append(f"{pad}    - {label}")
            lines.extend(
                render_props(sub["properties"], set(sub.get("required", [])), level + 2)
            )
    return lines


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        schema = json.load(f)

    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    is_options = schema.get("$id", "").endswith("options.schema.json")
    lines = []

    lines.append(f"# {schema.get('title', 'Schema')}")
    lines.append("")
    if "description" in schema:
        lines.append(schema["description"])
        lines.append("")
    if "$id" in schema:
        lines.append(f"- **Schema:** <{schema['$id']}>")
    if "$schema" in schema:
        lines.append(f"- **JSON Schema dialect:** <{schema['$schema']}>")
    lines.append("")

    lines.append("## Options" if is_options else "## Fields")
    lines.append("")
    lines.extend(render_props(props, required))
    lines.append("")

    notes = []
    for pattern in schema.get("patternProperties", {}):
        notes.append(f"Additional options whose names match `{pattern}` are allowed (extensions).")
    if schema.get("additionalProperties") is False:
        notes.append("Any other option name is rejected.")
    elif not schema.get("patternProperties"):
        notes.append("Implementations may add further fields.")
    if notes:
        lines.append("## Notes")
        lines.append("")
        for n in notes:
            lines.append(f"- {n}")
        lines.append("")

    lines.append("*This file is generated from the schema; do not edit it by hand.*")
    lines.append("")

    out = "\n".join(lines)
    if len(sys.argv) > 2:
        if sys.argv[2].endswith(".html"):
            out = to_html(out, lines[0].lstrip("# "))
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(out)
    else:
        sys.stdout.write(out)


STYLE = """
:root { color-scheme: light dark; }
body { font-family: system-ui, sans-serif; line-height: 1.5; max-width: 60rem;
       margin: 0 auto; padding: 1rem; }
code { background: #8882; padding: .1em .3em; border-radius: 3px;
       overflow-wrap: anywhere; }
"""


def to_html(markdown_text, title):
    """Convert the generated Markdown to a standalone HTML page.

    Needs the 'markdown' package (pip install markdown).
    """
    import markdown  # imported here so the Markdown-only mode has no dependency

    body = markdown.markdown(markdown_text)
    return (
        '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{title}</title>\n<style>{STYLE}</style>\n<body>\n"
        '<p><a href="../">&larr; All versions</a></p>\n'
        f"{body}\n</body>\n</html>\n"
    )


if __name__ == "__main__":
    main()
