"""Package a strict allowlist of v0.3 evidence; never bundle retail payloads."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = ROOT / 'reports/v0.3.0'
    preserved = []
    prior = ROOT / 'blackwater/dist/Aftershock-v0.2.0-dev.zip'
    with zipfile.ZipFile(prior) as archive:
        for relative in ['blackwater/build/Blackwater_v0.1.0.blend',
                         'blackwater/build/v0.2.0/Blackwater_v0.2.0.blend',
                         'blackwater/build/v0.2.0/Blackwater_Modular_Library.blend']:
            current = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            previous = hashlib.sha256(archive.read('Aftershock-v0.2.0-dev/' + relative)).hexdigest()
            assert current == previous, 'Previous Blender project changed: ' + relative
            preserved.append({'file': relative, 'sha256': current, 'matches_v02_release': True})
    (report / 'preserved-blender-projects.json').write_text(json.dumps(preserved, indent=2) + '\n')
    captions = [('original-baseline.jpg', 'Original baseline'),
                ('original-map.jpg', 'Original map location'),
                ('a32-building-lift-view.jpg', 'Scene translation experiment: no verified change'),
                ('a32-merged-lift-view.jpg', 'Merged geometry experiment: no verified change')]
    html = '<!doctype html><meta charset="utf-8"><title>Aftershock v0.3 evidence</title>'
    html += '<style>body{background:#182027;color:#eee;font:17px system-ui;margin:30px}img{max-width:100%}figure{margin:24px 0}</style>'
    html += '<h1>Aftershock v0.3 runtime evidence</h1><p>No native world modification is visually verified. These are retained game screenshots, not proof of successful integration. Camera, lighting and incidental animation may differ.</p>'
    for filename, caption in captions:
        assert (report / 'screenshots' / filename).is_file()
        html += f'<figure><figcaption>{caption}</figcaption><img src="screenshots/{filename}" alt="{caption}"></figure>'
    (report / 'comparison.html').write_text(html, encoding='utf-8')
    files = [ROOT / 'blackwater/docs/INTEGRATION_V03.md', ROOT / 'STATUS.md']
    tools = ['native_world_editor.py', 'native_scene.py', 'world_census.py',
             'native_mesh_patch.py', 'inspect_neon_target.py', 'build_merged_geometry_test.py',
             'runtime_archive_handles.py', 'runtime_mesh_probe.py', 'build_cell_signatures.py',
             'world_registration_leads.py', 'Set-ArchiveState.ps1', 'snapshot_v02.py',
             'inspect_game.py', 'package_v03_evidence.py']
    files += [ROOT / 'tools' / name for name in tools]
    files += [ROOT / 'tests' / name for name in ['test_native_world_editor.py', 'test_inspect_game.py']]
    evidence = ['original-restored.json', 'building-lift-installed.json', 'building-lift-restored.json',
                'merged-lift-installed.json', 'merged-lift-restored.json', 'final-archive-hashes.json',
                'preserved-blender-projects.json',
                'candidate-open-archives.json', 'merged-open-archives.json', 'editor-tests.txt',
                'building-lift-build.log', 'merged-lift-build.log', 'registration-leads.json',
                'neon-cell-residency.json', 'neon-cell-residency-rsx0.json',
                'neon-cell-residency-rsx1.json', 'comparison.html']
    files += [report / name for name in evidence]
    files += [report / 'screenshots' / name for name, _ in captions]
    for experiment in ['neon-a32-building-lift-01', 'neon-a32-merged-lift-02']:
        files += [ROOT / 'staging/v0.3.0/experiments' / experiment / name
                  for name in ['edit.json', 'deployment-contract.json']]
    assert len(files) == len(set(files))
    hashes = {str(path.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in files}
    out = ROOT / 'blackwater/dist/Aftershock-v0.3.0-evidence.zip'
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr('MANIFEST.json', json.dumps({'kind': 'research checkpoint; not a playable mod',
                                                    'sha256': hashes}, indent=2))
    with zipfile.ZipFile(out) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(hashes) | {'MANIFEST.json'}
        for name, expected in hashes.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == expected
    checksum = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix('.sha256').write_text(checksum + '  ' + out.name + '\n')
    print(json.dumps({'archive': str(out), 'files': len(hashes), 'sha256': checksum,
                      'zip_readback_verified': True}, indent=2))


if __name__ == '__main__':
    main()
