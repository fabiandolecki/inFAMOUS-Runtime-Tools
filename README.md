# inFAMOUS · Runtime Tools

Prepare isolated tests and record runtime evidence for BCUS98119. Start with [prepare_isolated_runtime.py](tools/prepare_isolated_runtime.py) and the [map research log](https://github.com/fabiandolecki/inFAMOUS-Map-Progress).

## Scope

This snapshot preserves the original tools and tests layout. Shared Python imports are copied into tools. Some scripts depend on local project settings, staged files, Blender or capture data excluded from Git. Review paths before running scripts that write files.

## Primary tools

- [build_keyboard_profile.py](tools/build_keyboard_profile.py)
- [package_v031_evidence.py](tools/package_v031_evidence.py)
- [package_v03_evidence.py](tools/package_v03_evidence.py)
- [prepare_backup.py](tools/prepare_backup.py)
- [prepare_isolated_runtime.py](tools/prepare_isolated_runtime.py)
- [runtime_archive_handles.py](tools/runtime_archive_handles.py)
- [runtime_mesh_probe.py](tools/runtime_mesh_probe.py)
- [snapshot_isolated_log.py](tools/snapshot_isolated_log.py)
- [snapshot_v02.py](tools/snapshot_v02.py)
- [stage_reference.py](tools/stage_reference.py)
- [verify_checkpoint.py](tools/verify_checkpoint.py)

## Local setup

Open PowerShell in the repository root. Create a Python environment with `python -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. Check the imports of the selected script for optional libraries. Blender scripts require Blender’s Python environment. Keep local inputs in the relative staging layout expected by each script. Generated reports, exports and game data stay outside Git.
