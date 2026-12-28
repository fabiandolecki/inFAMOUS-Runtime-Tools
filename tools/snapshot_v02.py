"""Copy current input/saves to a new immutable workspace snapshot before tests."""
import hashlib
import json
from pathlib import Path
import shutil
import argparse

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--name',default='pre-v02-test'); args=parser.parse_args()
    if not args.name.replace('-','').replace('_','').isalnum(): raise ValueError('Use a simple snapshot name')
    config=json.loads((ROOT/'project.local.json').read_text()); rpc=Path(config['rpcs3_directory'])
    out=ROOT/'backups'/args.name; out.mkdir(parents=True,exist_ok=True); files=[]
    sources=list((rpc/'config/input_configs').rglob('*.yml'))
    sources += [p for d in (rpc/'dev_hdd0/home/00000001/savedata').glob('BCUS98119*') for p in d.rglob('*') if p.is_file()]
    for p in sources:
        dest=out/p.relative_to(rpc); dest.parent.mkdir(parents=True,exist_ok=True); digest=hashlib.sha256(p.read_bytes()).hexdigest()
        if not dest.exists(): shutil.copy2(p,dest)
        assert hashlib.sha256(dest.read_bytes()).hexdigest()==digest,'Existing backup differs: '+str(p)
        files.append({'source':str(p),'backup':str(dest),'sha256':digest})
    (out/'manifest.json').write_text(json.dumps({'files':files,'source_files_modified':False},indent=2)+'\n'); print('Verified snapshot',len(files))

if __name__=='__main__': main()
