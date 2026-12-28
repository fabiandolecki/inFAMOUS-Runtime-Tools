"""Read an isolated RPCS3 log with Windows read/write/delete sharing enabled.

RPCS3 opens its files with delete access; ordinary readers can fail reciprocal
sharing checks. This tool requests only GENERIC_READ and never changes the log.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_shared(path, limit=256*1024*1024):
    kernel = C.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,W.HANDLE]
    kernel.CreateFileW.restype = W.HANDLE
    kernel.GetFileSizeEx.argtypes = [W.HANDLE,C.POINTER(C.c_longlong)]
    kernel.ReadFile.argtypes = [W.HANDLE,C.c_void_p,W.DWORD,C.POINTER(W.DWORD),C.c_void_p]
    kernel.CloseHandle.argtypes = [W.HANDLE]
    handle = kernel.CreateFileW(str(path),0x80000000,7,None,3,0,None)
    if handle == W.HANDLE(-1).value:
        raise C.WinError(C.get_last_error())
    try:
        size=C.c_longlong()
        if not kernel.GetFileSizeEx(handle,C.byref(size)):
            raise C.WinError(C.get_last_error())
        if not 0 <= size.value <= limit:
            raise ValueError('Log exceeds bounded snapshot size')
        chunks=[]; remaining=size.value
        while remaining:
            buffer=C.create_string_buffer(min(1024*1024,remaining)); actual=W.DWORD()
            if not kernel.ReadFile(handle,buffer,len(buffer),C.byref(actual),None):
                raise C.WinError(C.get_last_error())
            if not actual.value: break
            chunks.append(buffer.raw[:actual.value]);remaining-=actual.value
        return b''.join(chunks)
    finally:
        kernel.CloseHandle(handle)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name',required=True)
    args=parser.parse_args()
    if not args.name.replace('-','').replace('_','').isalnum(): raise ValueError('Simple evidence name required')
    source=ROOT/'staging/v0.3.2/rpcs3-isolated/log/RPCS3.log'
    out=ROOT/'reports/v0.3.2'/f'{args.name}.log'
    if out.exists(): raise ValueError('Preserve previous evidence')
    data=read_shared(source)
    out.write_bytes(data)
    print(json.dumps(dict(output=str(out),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),source_modified=False),indent=2))


if __name__=='__main__': main()
