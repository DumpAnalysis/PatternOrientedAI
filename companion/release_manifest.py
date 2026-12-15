"""Create or verify the local release manifest; excludes itself as a record.

The Python script is a payload file and is hashed like the others. Only the
MANIFEST.json artifact itself and generated Python cache files are excluded.
"""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parent


def entries():
    result = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.name == "MANIFEST.json" or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        blob = path.read_bytes()
        result.append({"path": path.relative_to(ROOT).as_posix(), "size": len(blob),
                       "sha256": hashlib.sha256(blob).hexdigest()})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    actual = entries()
    path = ROOT / "MANIFEST.json"
    if args.check:
        expected = json.loads(path.read_text())["files"]
        if expected != actual:
            raise SystemExit("Manifest mismatch: payload added, removed, or changed")
        print(json.dumps({"manifest_verified": True, "payload_files": len(actual)}))
    else:
        manifest = {"release": "Pattern-Oriented AI Version 5 companion", "profile": "poai/4",
                    "algorithm": "SHA256", "excludes": ["MANIFEST.json", "__pycache__/", "*.pyc"],
                    "files": actual}
        path.write_text(json.dumps(manifest, indent=2) + "\n")
        print(json.dumps({"manifest_created": True, "payload_files": len(actual)}))


if __name__ == "__main__":
    main()
