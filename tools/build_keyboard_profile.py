"""Prepare a temporary keyboard test profile; leave emulator files untouched."""

import hashlib
import json
from pathlib import Path
import re

PROJECT = Path(__file__).resolve().parents[1]


def main():
    config = json.loads((PROJECT / "project.local.json").read_text())
    source = Path(config["rpcs3_directory"]) / "config/input_configs/global/Default.yml"
    original = source.read_bytes()
    text = original.decode("utf-8-sig")
    player, separator, rest = text.partition("Player 2 Input:")
    if not separator or not player.startswith("Player 1 Input:"):
        raise RuntimeError("Unexpected controller config layout")
    replacements = {
        "Handler": "Keyboard", "Device": "Keyboard",
        "Left Stick Left": "A", "Left Stick Down": "S", "Left Stick Right": "D", "Left Stick Up": "W",
        "Right Stick Left": "J", "Right Stick Down": "K", "Right Stick Right": "L", "Right Stick Up": "I",
        "Start": "Return", "Select": "Space", "PS Button": "Backspace",
        "Square": "Z", "Cross": "X", "Circle": "C", "Triangle": "V",
        "Left": "Left", "Down": "Down", "Right": "Right", "Up": "Up",
        "L1": "Q", "L2": "R", "L3": "F", "R1": "E", "R2": "T", "R3": "G",
    }
    for key, value in replacements.items():
        pattern = r"(?m)^(\s*" + re.escape(key) + r":)[^\r\n]*"
        player, count = re.subn(pattern, lambda m: m[1] + " " + value, player)
        if count != 1:
            raise RuntimeError(f"Expected one config field: {key}")
    encoded = (player + separator + rest).encode("utf-8")
    destination = PROJECT / "staging/input-test/Default.yml"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(encoded)
    backup = PROJECT / "backups/pre-sign-test/input/global/Default.yml"
    if backup.read_bytes() != original:
        raise RuntimeError("Original controls changed since backup; refusing setup")
    record = {"source": str(source), "candidate": str(destination), "backup": str(backup),
              "original_sha256": hashlib.sha256(original).hexdigest(),
              "candidate_sha256": hashlib.sha256(encoded).hexdigest(),
              "scope": "Temporary player 1 keyboard mapping; players 2-7 preserved"}
    (PROJECT / "reports/input-test.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
