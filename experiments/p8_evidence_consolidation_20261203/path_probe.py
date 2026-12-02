from audit import *
import struct,io,collections
src=W/'accel/lookahead/gemm_bnn_native_completion/source'
exe=D/'build/path_probe'
subprocess.run(['g++','-std=c++17','-O2','-ffp-contract=off','-I'+str(src/'round6_1'),'-I'+str(src/'include'),D/'path_probe.cpp','-o',exe],check=True)
result={}
for case in 'CD':
    data=read(D/'trace_summary.json')[case];p=D/'scratch'/case
    e=data['first_same_ipin_example'];key=data['source_order'].index(next(k for k in data['source_order'] if k[0]==e['source']))
    f=p/'replay-ipins.bin'
    out=cmd([exe,P6/'runs/qualification'/case/'ref/capture.bin',str(key),str(e['ipin']),f])
    blob=(p/'stock-events.bin').read_bytes();start=blob.index(struct.pack('=4I',0xffffffff,*data['source_order'][key]))+16
    end=blob.index(struct.pack('=4I',0xffffffff,*data['source_order'][key+1]),start) if key+1<len(data['source_order']) else len(blob)
    assert f.read_bytes()==blob[start:end]
    chains={}
    for arm in ('stock','fixed'):
        v=list(reversed([[int(k) for k in line.split(',')[1:]] for line in out.splitlines() if line.startswith(arm+',')]))
        assert v[-1][1:3]==e[arm]
        fp=lambda bits:struct.unpack('=f',struct.pack('=I',bits))[0]
        for parent,child in zip(v,v[1:]):
            for i in (1,2):
                assert struct.pack('=f',fp(parent[i])+fp(child[2+i]))==struct.pack('=I',child[i])
        chains[arm]=v
    fixed={v[0]:v for v in chains['fixed']}
    first=next(v for v in chains['stock'] if v[0] in fixed and v[1:3]!=fixed[v[0]][1:3])
    result[case]=dict(source=e['source'],target=e['ipin'],exact_stock_callback_records=(end-start)//16,
        first_different_common_node_on_stock_witness=[first,fixed[first[0]]],
        same_addend_multiset=sorted(x[3:] for x in chains['stock'][1:])==sorted(x[3:] for x in chains['fixed'][1:]),paths=chains)
dump('path_witnesses.json',result)
