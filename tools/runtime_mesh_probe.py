"""Read-only, bounded RPCS3 residency probe for owner-supplied mesh signatures.

Requests PROCESS_QUERY_INFORMATION | PROCESS_VM_READ only. Never writes process
memory, changes protections, injects code, or saves memory dumps. A match proves
bytes are resident somewhere in the process, not that a draw used them.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
from pathlib import Path
import time
from world_census import ROOT
from infamous_xpp_textures.xpp import parse_xpp
from infamous_xpp_textures.mesh import find_mesh_sections


class ProcessEntry(C.Structure):
    _fields_=[('dwSize',W.DWORD),('cntUsage',W.DWORD),('th32ProcessID',W.DWORD),('th32DefaultHeapID',C.c_size_t),('th32ModuleID',W.DWORD),('cntThreads',W.DWORD),('th32ParentProcessID',W.DWORD),('pcPriClassBase',W.LONG),('dwFlags',W.DWORD),('szExeFile',W.WCHAR*260)]


class MemoryInfo(C.Structure):
    _fields_=[('BaseAddress',C.c_void_p),('AllocationBase',C.c_void_p),('AllocationProtect',W.DWORD),('RegionSize',C.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]


def signatures(cell='A16',candidate_path=None,record_index=None):
    if cell!='A16' or record_index is not None:
        from native_scene import parse_records
        names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
        source=(ROOT/f'staging/v0.3.0/{cell}/original/{cell}.xpp').read_bytes()
        parsed,records=parse_records(source,names,cell.lower())
        if record_index is None or not 0<=record_index<len(records): raise ValueError('Select one scene record')
        address=parsed.data_offset+records[record_index].payload_offset+20
        result=[]
        for label,blob in [('original',source),('candidate',candidate_path.read_bytes() if candidate_path else source)]:
            pattern=blob[address:address+48]
            result.append({'id':f'{cell}-{label}-scene-{record_index}','pattern':pattern,'sha256':hashlib.sha256(pattern).hexdigest(),'matches':[]})
        return result
    source=(ROOT/'staging/A16/original/A16.xpp').read_bytes()
    candidate=(ROOT/'staging/v0.2.0/building-shift/A16.xpp').read_bytes()
    audit=json.loads((ROOT/'staging/v0.2.0/building-shift/mesh-audit.json').read_text())
    selected={s['record_offset'] for s in audit['sections'][:6]}
    parsed=parse_xpp(source,len(source)); sections=find_mesh_sections(source,parsed)
    patterns=[]
    for section in sections:
        if section.record_offset not in selected: continue
        address=parsed.data_offset+section.position_offset
        for label,data in [('original',source),('candidate',candidate)]:
            pattern=data[address:address+64]
            patterns.append({'id':label+'-'+hex(section.record_offset),'pattern':pattern,'sha256':hashlib.sha256(pattern).hexdigest(),'matches':[]})
    return patterns


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--max-mib',type=int,default=1024); ap.add_argument('--seconds',type=int,default=90); ap.add_argument('--region-max-mib',type=int,default=512); ap.add_argument('--region-base',type=lambda s:int(s,0)); ap.add_argument('--signature-file',type=Path); ap.add_argument('--cell',default='A16'); ap.add_argument('--record',type=int); ap.add_argument('--candidate',type=Path); ap.add_argument('--report',type=Path,default=ROOT/'reports/v0.2.0/runtime-residency.json'); args=ap.parse_args()
    if not args.report.resolve().is_relative_to(ROOT.resolve()): raise ValueError('Report must stay in workspace')
    if not 1<=args.max_mib<=4096 or not 1<=args.seconds<=180: raise ValueError('Invalid scan bound')
    kernel=C.WinDLL('kernel32',use_last_error=True)
    kernel.CreateToolhelp32Snapshot.restype=W.HANDLE
    kernel.Process32FirstW.argtypes=[W.HANDLE,C.POINTER(ProcessEntry)]; kernel.Process32NextW.argtypes=[W.HANDLE,C.POINTER(ProcessEntry)]
    kernel.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; kernel.OpenProcess.restype=W.HANDLE
    kernel.CloseHandle.argtypes=[W.HANDLE]
    kernel.VirtualQueryEx.argtypes=[W.HANDLE,C.c_void_p,C.POINTER(MemoryInfo),C.c_size_t]; kernel.VirtualQueryEx.restype=C.c_size_t
    kernel.ReadProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)]
    snap=kernel.CreateToolhelp32Snapshot(2,0); entry=ProcessEntry(); entry.dwSize=C.sizeof(entry); pids=[]
    try:
        ok=kernel.Process32FirstW(snap,C.byref(entry))
        while ok:
            if entry.szExeFile.lower()=='rpcs3.exe': pids.append(entry.th32ProcessID)
            ok=kernel.Process32NextW(snap,C.byref(entry))
    finally: kernel.CloseHandle(snap)
    if len(pids)!=1: raise RuntimeError('Expected one running RPCS3 process; found '+str(len(pids)))
    handle=kernel.OpenProcess(0x410,False,pids[0])
    if not handle: raise C.WinError(C.get_last_error())
    if args.signature_file:
        patterns=json.loads(args.signature_file.read_text())
        if not 0<len(patterns)<=200: raise ValueError('Signature count limit')
        for row in patterns:
            row['pattern']=bytes.fromhex(row.pop('pattern_hex')); row['matches']=[]
            if not 16<=len(row['pattern'])<=64 or hashlib.sha256(row['pattern']).hexdigest()!=row['sha256']: raise ValueError('Invalid signature')
    else: patterns=signatures(args.cell,args.candidate,args.record)
    regions=[]; address=0; started=time.monotonic()
    try:
        while address<0x7fffffffffff:
            info=MemoryInfo()
            if not kernel.VirtualQueryEx(handle,C.c_void_p(address),C.byref(info),C.sizeof(info)): break
            base=info.BaseAddress or 0; size=info.RegionSize
            if not size or base+size<=address: break
            if info.State==0x1000 and not info.Protect&0x100 and info.Protect&0xff in (2,4,8,0x20,0x40,0x80): regions.append((base,size,info.Protect,info.Type))
            address=base+size
        # Larger committed allocations first: likely guest RAM/graphics buffers.
        excluded=[r for r in regions if r[1]>args.region_max_mib*1024*1024]
        regions=[r for r in regions if r[1]<=args.region_max_mib*1024*1024]
        if args.region_base is not None:
            regions=[r for r in regions if r[0]==args.region_base]
            if len(regions)!=1: raise ValueError('Requested region is not currently mapped/readable')
        regions.sort(key=lambda r:(r[3]==0x40000,r[1]),reverse=True); scanned=0; failures=0; limit=args.max_mib*1024*1024
        for base,size,protect,memory_type in regions:
            offset=0; previous=b''
            while offset<size and scanned<limit and time.monotonic()-started<args.seconds:
                length=min(4*1024*1024,size-offset,limit-scanned); buffer=C.create_string_buffer(length); count=C.c_size_t()
                ok=kernel.ReadProcessMemory(handle,C.c_void_p(base+offset),buffer,length,C.byref(count))
                if count.value:
                    blob=previous+buffer.raw[:count.value]
                    for row in patterns:
                        pos=0
                        while len(row['matches'])<16:
                            match=blob.find(row['pattern'],pos)
                            if match<0: break
                            found=hex(base+offset-len(previous)+match)
                            if found not in row['matches']: row['matches'].append(found)
                            pos=match+1
                    previous=blob[-63:]
                else: failures+=1; previous=b''
                offset+=length; scanned+=length
            if scanned>=limit or time.monotonic()-started>=args.seconds: break
        report={'schema':'aftershock-runtime-residency-v1','read_only':True,'pid':pids[0],'scanned_bytes':scanned,'read_failures':failures,'elapsed_seconds':round(time.monotonic()-started,2),'total_readable_region_bytes':sum(r[1] for r in regions),'complete_scan':scanned>=sum(r[1] for r in regions),'largest_regions':[{'base':hex(b),'bytes':s,'protect':hex(p),'type':hex(t)} for b,s,p,t in sorted(regions,key=lambda r:r[1],reverse=True)[:25]],'patterns':[{k:v for k,v in row.items() if k!='pattern'} for row in patterns],'interpretation':'Exact signature residency only. Not a rendered mesh, world placement, collision or visual proof.'}
        out=args.report; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    finally: kernel.CloseHandle(handle)


if __name__=='__main__': main()
