"""Record RPCS3 open game archive paths only; no injection or memory writes."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'vendor/python'))
import psutil

ap=argparse.ArgumentParser(); ap.add_argument('--report',type=Path,required=True); args=ap.parse_args()
if not args.report.resolve().is_relative_to(ROOT.resolve()): raise ValueError('Report outside workspace')
procs=[p for p in psutil.process_iter(['name','exe']) if (p.info['name'] or '').lower()=='rpcs3.exe']
if len(procs)!=1: raise RuntimeError('Expected one RPCS3 process')
proc=procs[0]; expected=json.loads((ROOT/'project.local.json').read_text())['rpcs3_directory']
if Path(proc.exe()).parent.resolve()!=Path(expected).resolve(): raise RuntimeError('Unexpected emulator path')
paths=sorted({f.path for f in proc.open_files() if any(s in f.path.lower() for s in ('.psarc','.iso','oid_manifest'))})
report={'schema':'aftershock-open-archive-observation-v1','pid':proc.pid,'timestamp_utc':datetime.now(timezone.utc).isoformat(),'open_game_files':paths,'interpretation':'OS handle paths establish open files, not an individual mesh draw or modification visibility.'}
args.report.write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))
