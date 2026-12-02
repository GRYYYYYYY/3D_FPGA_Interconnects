"""Read the vendor VprMapLookahead {Matrix {dims, data: List(Entry {value})}} layout."""
from study import *
import struct,math,itertools
class Map:
    def __init__(self,path):
        self.data=path.read_bytes()
        n=struct.unpack_from('<I',self.data)[0]+1
        sizes=struct.unpack_from('<'+'I'*n,self.data,4)
        self.base=[];offset=((n+2)//2)*8
        for size in sizes:self.base.append(offset);offset+=size*8
        assert offset==len(self.data)
        sg,m,head=self.pointer(0,0)
        assert head&3==0
        sg,m,head=self.pointer(sg,m+((head>>32)&65535))
        assert head&3==0 and head>>48==2
        p=m+((head>>32)&65535)
        sec,d,tag=self.pointer(sg,p)
        assert tag&3==1 and tag>>32&7==5
        self.dims=[self.word(sec,d+i) for i in range(tag>>35)]
        sec,d,tag=self.pointer(sg,p+1)
        assert tag&3==1 and tag>>32&7==7
        element=self.word(sec,d)
        length=(element>>2)&0x3fffffff
        assert element&3==0 and element>>32==65536 and length==math.prod(self.dims)
        self.costs=[]
        for i in range(length):
            s,x,t=self.pointer(sec,d+1+i)
            assert t&3==0 and (t>>32&65535)==1
            self.costs.append(self.word(s,x))
    def word(self,s,i):
        return struct.unpack_from('<Q',self.data,self.base[s]+i*8)[0]
    def pointer(self,s,i):
        tag=self.word(s,i)
        if tag&3==2:
            seg=tag>>32;landing=(tag>>3)&0x1fffffff
            if tag&4:
                obj=self.word(seg,landing)
                assert obj&7==2
                return obj>>32,(obj>>3)&0x1fffffff,self.word(seg,landing+1)
            return self.pointer(seg,landing)
        offset=(tag>>2)&0x3fffffff
        if offset&(1<<29):offset-=1<<30
        return s,i+1+offset,tag
def compare(c):
    root=P/'runs/qualification'/c
    stock,ref=(Map(root/a/'wire_map.bin') for a in ('stock','ref'))
    assert stock.dims==ref.dims
    for a in ('compact','geometry'):
        other=Map(root/a/'wire_map.bin');assert other.dims==ref.dims and other.costs==ref.costs
    mismatch=[];different=[0,0];special=0
    for coords,a,b in zip(itertools.product(*(range(d) for d in ref.dims)),stock.costs,ref.costs):
        if a==b:continue
        av=struct.unpack('<ff',struct.pack('<Q',a));bv=struct.unpack('<ff',struct.pack('<Q',b))
        for field in (0,1):different[field]+=((a>>(32*field))&0xffffffff)!=((b>>(32*field))&0xffffffff)
        special+=any(not math.isfinite(f) for f in av+bv)
        mismatch.append(dict(case=c,coord='/'.join(map(str,coords)),stock_bits=f'{a:016x}',fixed_bits=f'{b:016x}',
                             stock_delay=av[0],fixed_delay=bv[0],stock_congestion=av[1],fixed_congestion=bv[1]))
    return dict(case=c,entries=len(ref.costs),different_pairs=len(mismatch),different_delay=different[0],different_congestion=different[1],mismatches_with_nonfinite=special),mismatch
if __name__=='__main__':
    stats=[];examples=[]
    for c in sys.argv[1:]:
        r,d=compare(c);stats.append(r);examples+=d
    write_table(P/'stock_map_comparison.csv',stats)
    if examples:write_table(P/'stock_map_differences.csv',examples)
