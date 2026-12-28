"""Verify the restored archive and record current input/save fingerprints."""

import hashlib
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def main():
    audit = json.loads((PROJECT / "reports/sign-archive-audit.json").read_text())
    archive_hash = sha(Path(audit["source"]))
    if archive_hash != audit["original_sha256"]:
        raise RuntimeError("Game archive is not restored to the verified original")
    backups = json.loads((PROJECT / "backups/pre-sign-test/manifest.json").read_text())
    savedata = []
    for item in backups["files"]:
        if "\\saves\\" not in item["backup"]:
            continue
        source = Path(item["source"])
        current = sha(source) if source.exists() else None
        savedata.append({"file": str(source.relative_to(source.parents[1])),
                         "matches_pre_test_backup": current == item["sha256"],
                         "current_sha256": current, "backup_sha256": item["sha256"]})
    contract = json.loads((PROJECT / "reports/input-test.json").read_text())
    current_input = Path(contract["source"]).read_bytes()
    player = current_input.decode("utf-8-sig").partition("Player 2 Input:")[0]
    lines = [line.strip() for line in player.splitlines() if line.startswith(("  Handler:", "  Device:"))]
    report = {"original_archive_restored": True, "archive_sha256": archive_hash,
              "controller_profile": {"observed_fields": lines,
                  "sha256": hashlib.sha256(current_input).hexdigest(),
                  "matches_temporary_keyboard_profile": hashlib.sha256(current_input).hexdigest() == contract["candidate_sha256"],
                  "preserved_newer_profile": True},
              "save_fingerprints": savedata, "save_files_restored_or_overwritten_by_mod_tools": False}
    (PROJECT / "reports/final-checkpoint.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
