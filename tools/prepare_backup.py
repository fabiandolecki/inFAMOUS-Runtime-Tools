"""Snapshot the original install1 archive, input profile and inFAMOUS saves."""

import hashlib
import json
from pathlib import Path
import shutil

PROJECT = Path(__file__).resolve().parents[1]


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def main():
    config = json.loads((PROJECT / "project.local.json").read_text())
    rpc = Path(config["rpcs3_directory"])
    root = PROJECT / "backups/pre-sign-test"
    root.mkdir(parents=True, exist_ok=True)
    originals = [(Path(config["installed_game_data"]) / "USRDIR/cache/psarc/install1/infamous1.psarc_s", Path("archives/infamous1.psarc_s"))]
    originals.extend((p, Path("input") / p.relative_to(rpc / "config/input_configs")) for p in (rpc / "config/input_configs").rglob("*.yml"))
    saves = rpc / "dev_hdd0/home/00000001/savedata"
    for folder in saves.glob("BCUS98119*"):
        originals.extend((p, Path("saves") / p.relative_to(saves)) for p in folder.rglob("*") if p.is_file())
    records = []
    for source, relative in originals:
        destination = root / relative
        source_hash = sha256(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            shutil.copy2(source, destination)
        if sha256(destination) != source_hash:
            raise RuntimeError(f"Backup differs from current source: {source}; preserving both")
        records.append({"source": str(source), "backup": str(destination), "sha256": source_hash, "bytes": source.stat().st_size})
    manifest = {"files": records, "game_files_modified": False}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified {len(records)} backups in {root}")


if __name__ == "__main__":
    main()
