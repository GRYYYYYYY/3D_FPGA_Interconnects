from study import *
import struct,math,hashlib
def golden(c):
    root=P/'runs/qualification'/c;meta=read(root/'samples.json')
    with (root/'ref/capture.bin').open('rb') as f:
        f.seek(-8*meta['samples']*meta['cells'],2);return f.read()
def check(c,data,rec):
    ref=P/'runs/qualification'/c
    gold=golden(c);mask=lambda b:bytes(math.isnan(d) for d,v in struct.iter_unpack('ff',b))
    a,b=mask(data),mask(gold)
    return dict(array_equal=data==gold,missing_equal=a==b,missing=sum(a),map_equal=rec['wire_map.bin']==read(ref/'ref/receipt.json')['wire_map.bin'],
                sample_sha256=hashlib.sha256(data).hexdigest(),map_sha256=rec['wire_map.bin'])
def qualify(c):
    root=P/'runs/qualification'/c
    for arm in ('stock','ref','compact','geometry'):
        p=root/arm;args,env=args_for(c,arm,p);rec=invoke(p,args,env);validate(p,args,rec)
        assert 'router_opts.do_check_rr_graph: true' in (p/'process.log').read_text()
        if arm=='ref':save(root/'samples.json',capture(p/'capture.bin'))
        if arm in ('compact','geometry'):
            result=check(c,(p/'samples.bin').read_bytes(),rec);save(p/'check.json',result)
            assert all(result[k] for k in ('array_equal','missing_equal','map_equal'))
    save(root/'complete.json',dict(case=c,routes=4,readbacks=4))
if __name__=='__main__':
    for case in CASES:qualify(case)
