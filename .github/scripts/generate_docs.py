#!/usr/bin/env python3
"""Generate a Markdown reference from options.schema.json.

Usage: python3 generate_docs.py options.schema.json [output.md]
Writes to stdout when no output file is given. Standard library only.
"""
import json
import sys


def esc(text):
    """Make text safe inside a Markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def fmt_type(d):
    if "const" in d:
        return f"`{json.dumps(d['const'])}`"
    if "enum" in d:
        return " \\| ".join(f"`{json.dumps(v)}`" for v in d["enum"])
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
        t = " or ".join(t)
    out = f"`{t}`"
    if extras:
        out += " (" + ", ".join(extras) + ")"
    return out


def fmt_default(d):
    if "default" not in d:
        return "—"
    return f"`{json.dumps(d['default'])}`"


def fmt_description(d):
    text = esc(d.get("description", ""))
    if "examples" in d:
        ex = ", ".join(f"`{json.dumps(e)}`" for e in d["examples"])
        text += f" Examples: {ex}."
    return text


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        schema = json.load(f)

    props = schema.get("properties", {})
    required = set(schema.get("required", []))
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

    lines.append("## Options")
    lines.append("")
    lines.append("| Option | Type / allowed values | Default | Required | Description |")
    lines.append("|---|---|---|---|---|")
    for name, d in props.items():
        req = "yes" if name in required else "no"
        lines.append(
            f"| `{name}` | {fmt_type(d)} | {fmt_default(d)} | {req} | {fmt_description(d)} |"
        )
    lines.append("")

    notes = []
    if schema.get("patternProperties"):
        for pattern in schema["patternProperties"]:
            notes.append(f"Additional options whose names match `{pattern}` are allowed (extensions).")
    if schema.get("additionalProperties") is False:
        notes.append("Any other option name is rejected.")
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
body { font-family: system-ui, sans-serif; line-height: 1.5; max-width: 72rem;
       margin: 0 auto; padding: 1rem; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #8884; padding: .4rem .6rem; text-align: left;
         vertical-align: top; }
th { background: #8882; }
code { background: #8882; padding: .1em .3em; border-radius: 3px;
       overflow-wrap: anywhere; }
"""


def to_html(markdown_text, title):
    """Convert the generated Markdown to a standalone HTML page.

    Needs the 'markdown' package (pip install markdown).
    """
    import markdown  # imported here so the Markdown-only mode has no dependency

    body = markdown.markdown(markdown_text, extensions=["tables"])
    return (
        '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{title}</title>\n<style>{STYLE}</style>\n<body>\n{body}\n</body>\n</html>\n"
    )


if __name__ == "__main__":
    main()
