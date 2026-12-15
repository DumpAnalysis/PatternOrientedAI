"""Read canonical local JSON; emit its narrow, deterministic YAML view.

No YAML parser is part of the runnable companion. Generated YAML is for the
book and inspection. JSON remains the source of truth. This emitter supports
the JSON value types used by these fixtures; it is not a general YAML library.
"""
from pathlib import Path
import json
import re
import textwrap

ROOT = Path(__file__).resolve().parent
PROFILE = "poai/4"


def load_json(relative):
    with (ROOT / relative).open(encoding="utf-8") as source:
        return json.load(source)


def canonical_documents():
    for folder in ("book_records", "fixtures"):
        for path in sorted((ROOT / folder).glob("*.json")):
            yield path.relative_to(ROOT).as_posix(), json.loads(path.read_text(encoding="utf-8"))


def scalar(value):
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return json.dumps(value, allow_nan=False)
    if not isinstance(value, str):
        raise TypeError("expected a JSON scalar")
    plain = re.fullmatch(r"[A-Za-z_][A-Za-z0-9_./ -]*", value)
    reserved = value.lower() in {"true", "false", "null", "yes", "no", "on", "off", "~"}
    return value if plain and not reserved and value == value.strip() else json.dumps(value, ensure_ascii=False)


def emit_yaml(value, *, width=42):
    """Produce YAML equivalent to fixture JSON, with short book-ready lines."""
    lines = []

    def item(value, indent, prefix=""):
        pad = " " * indent
        if isinstance(value, dict):
            if prefix:
                lines.append(pad + prefix.rstrip())
                indent += 2
                pad = " " * indent
            for key, child in value.items():
                if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
                    raise ValueError("fixture keys must use simple identifiers")
                item(child, indent, key + ": ")
        elif isinstance(value, list):
            compact = None
            if all(not isinstance(x, (list, dict)) for x in value):
                compact = "[" + ", ".join(scalar(x) for x in value) + "]"
            if compact is not None and len(pad + prefix + compact) <= width:
                lines.append(pad + prefix + compact)
            else:
                lines.append(pad + prefix.rstrip())
                for child in value:
                    item(child, indent + 2, "- ")
        else:
            token = scalar(value)
            if len(pad + prefix + token) <= width:
                lines.append(pad + prefix + token)
            elif len(token) <= width - indent - 2:
                lines.extend((pad + prefix.rstrip(), " " * (indent + 2) + token))
            elif isinstance(value, str) and " " in value and "\n" not in value and "  " not in value:
                lines.append(pad + prefix + ">-")
                parts = textwrap.wrap(value, width=width-indent-2, break_long_words=False, break_on_hyphens=False)
                lines.extend(" " * (indent + 2) + part for part in parts)
            else:
                raise ValueError("scalar cannot fit the requested line width")

    item(value, 0)
    return "\n".join(lines) + "\n"


def generated_book_records(*, check=False):
    checked = []
    for path in sorted((ROOT / "book_records").glob("*.json")):
        text = emit_yaml(json.loads(path.read_text(encoding="utf-8")))
        yaml_path = path.with_suffix(".yaml")
        if check:
            if not yaml_path.exists() or yaml_path.read_text(encoding="utf-8") != text:
                raise ValueError(f"generated view differs: {yaml_path.name}")
        else:
            yaml_path.write_text(text, encoding="utf-8")
        checked.append(yaml_path.name)
    return checked


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare generated views without changing them")
    args = parser.parse_args()
    print(json.dumps({"generated_views": generated_book_records(check=args.check)}, indent=2))
