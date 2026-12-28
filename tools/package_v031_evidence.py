"""Bundle source and compact evidence; exclude retail geometry/capture payloads."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = ROOT/'reports/v0.3.1'
    capture = json.loads((report/'rsx-capture-index.json').read_text())
    summary = dict(capture_sha256=capture['capture_sha256'], tiles=capture['tiles'],
                   memory_blocks=len(capture['memory_blocks']), payloads=len(capture['payloads']),
                   replay_commands=len(capture['commands']), matches=len(capture['matches']),
                   replay_references_validated=capture['replay_references_validated'],
                   register_tail_offset=capture['register_tail_offset'], register_tail_bytes=capture['register_tail_bytes'],
                   interpretation=capture['interpretation'])
    (report/'rsx-capture-summary.json').write_text(json.dumps(summary, indent=2))
    sources = {}
    for path in sorted((ROOT/'research/rpcs3-v031').iterdir()):
        if path.is_file():
            sources[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (report/'rpcs3-source-fingerprints.json').write_text(json.dumps(dict(revision='0ca5eb0e', sha256=sources), indent=2))
    files = [ROOT/'blackwater/docs/RESOURCE_IDENTIFICATION_V031.md', ROOT/'STATUS.md',
             ROOT/'blackwater/scripts/reconstruct_native_cell.py',
             ROOT/'exports/v0.3.1/reconstruction/verification.json',
             ROOT/'exports/v0.3.1/reconstruction/A32_raw_partial.png']
    tools = ['resource_identification.py', 'resource_browser.html', 'match_rsx_capture.py',
             'rsx_capture_index.py', 'prove_native_draws.py', 'archive_read_correlator.py',
             'compare_disc_archives.py', 'package_v031_evidence.py', 'world_census.py',
             'native_scene.py', 'native_world_editor.py', 'native_mesh_patch.py']
    files += [ROOT/'tools'/name for name in tools]
    tests = ['test_resource_identification.py', 'test_archive_read_correlator.py', 'test_rsx_capture_index.py']
    files += [ROOT/'tests'/name for name in tests]
    evidence = ['tests.txt', 'archive-resource-index.json', 'capture-matches.json', 'native-draw-proofs.json',
                'disc-installed-archive-comparison.json', 'rsx-capture-summary.json', 'rpcs3-source-fingerprints.json']
    files += [report/name for name in evidence]
    files += sorted((report/'screenshots').glob('*'))
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    assert len(hashes) == len(files)
    out = ROOT/'blackwater/dist/Aftershock-v0.3.1-evidence.zip'
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr('MANIFEST.json', json.dumps(dict(kind='resource identification research; not a playable release', sha256=hashes), indent=2))
    with zipfile.ZipFile(out) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(hashes)|{'MANIFEST.json'}
        for name, expected in hashes.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == expected
    checksum = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix('.sha256').write_text(checksum+'  '+out.name+'\n')
    print(json.dumps(dict(archive=str(out), files=len(files), bytes=out.stat().st_size,
                          sha256=checksum, zip_readback_verified=True), indent=2))


if __name__ == '__main__':
    main()
