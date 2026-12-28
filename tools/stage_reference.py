"""Copy one package out of a source PSARC into workspace staging."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "vendor/infamous-xpp-textures/src"))


def main():
    from infamous_xpp_textures.psarc import extract_entry

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--psarc", type=Path, required=True)
    parser.add_argument("--entry", required=True)
    args = parser.parse_args()
    name = args.entry.lstrip("/")
    if "/" in name or "\\" in name or not name.lower().endswith(".xpp") or ":" in name:
        parser.error("Choose one top-level .xpp entry")
    source = args.psarc.resolve(strict=True)
    destination = PROJECT / "staging" / Path(name).stem / "original"
    if destination.resolve().is_relative_to(source.parent):
        parser.error("Staging must be outside the source archive directory")
    payload = extract_entry(source, args.entry)
    destination.mkdir(parents=True, exist_ok=True)
    package = destination / name
    if package.exists():
        if package.read_bytes() != payload:
            raise SystemExit("Existing reference differs; preserve it and use a separate workspace.")
    else:
        with package.open("xb") as handle:
            handle.write(payload)
    provenance = {
        "source_archive": str(source),
        "source_archive_bytes": source.stat().st_size,
        "source_archive_mtime_ns": source.stat().st_mtime_ns,
        "entry": args.entry,
        "package_bytes": len(payload),
        "package_sha256": hashlib.sha256(payload).hexdigest(),
        "original_package": str(package),
        "game_files_modified": False,
    }
    (destination / "source.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(provenance, indent=2))


if __name__ == "__main__":
    main()
