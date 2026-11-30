"""Identify the faulting native code location using ELF core notes and matching load segments."""
import json
import struct
import subprocess
from pathlib import Path
from run_native import here, sha

def segments(file):
    file.seek(0)
    ident=file.read(16)
    assert ident[:6]==b'\x7fELF\x02\x01'
    hdr=struct.unpack('<HHIQQQIHHHHHH',file.read(48))
    count,size,offset=hdr[9],hdr[8],hdr[4]
    file.seek(offset)
    return [struct.unpack('<IIQQQQQQ',file.read(size)) for _ in range(count)]

def inspect(directory,report='lstm_stock_core.json'):
    core,=directory.glob('core.*')
    regs=[]
    maps=[]
    with core.open('rb') as f:
        for typ,flags,off,va,pa,length,mem,align in segments(f):
            if typ!=4:
                continue
            f.seek(off);data=f.read(length);i=0
            while i<len(data):
                namesz,sz,note=struct.unpack_from('<III',data,i);i+=12
                name=data[i:i+namesz].rstrip(b'\x00');i+=(namesz+3)&~3
                value=data[i:i+sz];i+=(sz+3)&~3
                if name!=b'CORE':
                    continue
                if note==1:
                    sig=struct.unpack_from('<h',value,12)[0]
                    pid=struct.unpack_from('<i',value,32)[0]
                    rip=struct.unpack_from('<Q',value,112+8*16)[0]
                    regs.append((sig,pid,rip))
                if note==0x46494c45:
                    n,page=struct.unpack_from('<QQ',value)
                    paths=value[16+24*n:].split(b'\x00')
                    for j in range(n):
                        start,end,foff=struct.unpack_from('<QQQ',value,16+24*j)
                        maps.append((start,end,foff*page,paths[j].decode(errors='replace')))
    sig,pid,pc=regs[0]
    assert sig==11
    start,end,off,path=next(m for m in maps if m[0]<=pc<m[1])
    object_file=Path(path)
    file_offset=pc-start+off
    with object_file.open('rb') as f:
        seg=next(x for x in segments(f) if x[0]==1 and x[2]<=file_offset<x[2]+x[5])
        symbol_addr=file_offset-seg[2]+seg[3]
    resolved=subprocess.check_output(['addr2line','-f','-C','-i','-e',object_file,hex(symbol_addr)],text=True)
    record=dict(core_path=str(core),core_sha256=sha(core),bytes=core.stat().st_size,signal=sig,threads=len(regs),
                mapped_object=path,object_sha256=sha(object_file),instruction_vaddr=hex(symbol_addr),symbol=resolved.strip(),
                boundary='Faulting instruction only. A causal data race or source line requires additional evidence.')
    (here/'evidence'/report).write_text(json.dumps(record,indent=2)+'\n')
    print(resolved)
if __name__=='__main__':
    inspect(here/'runs/failed_blocks/lstm-1130-a/lstm/1/stock')
