from service_trial import *
def run():
    root=Path(tempfile.mkdtemp(dir=D/'runs',prefix='preflight-'))
    r=REQUESTS['replay'][0];c=r['case'];key=cache_key(c,'M2',8);entry=root/hvalue(key)
    publish(entry,key,GOLD[c]/'stock',GOLD_BYTES[c]);assert valid(entry,key,c)
    tests={}
    for k in key:
        changed=dict(key);changed[k]='changed'
        tests[k]=hvalue(changed)!=hvalue(key) and not valid(entry,changed,c)
    for f in ('samples.bin','wire_map.bin'):
        path=entry/f;b=path.read_bytes();path.write_bytes(bytes([b[0]^1])+b[1:])
        tests['corrupt_'+f]=not valid(entry,key,c);path.write_bytes(b)
    shutil.copyfile(DSET[c]/'packed.net',root/'packed.net')
    _,check=native_call(root/'native',r,'M2','',entry);validate(*check)
    assert all(tests.values());save(D/'cache_preflight.json',dict(negative=tests,native=read(root/'native/check.json'),readback=read(root/'native/readback/receipt.json')))
if __name__=='__main__':run()
