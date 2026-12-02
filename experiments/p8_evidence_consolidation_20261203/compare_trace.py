"""Reconstruct both native maps from the observed ordered pre-reduction IPIN pairs."""
from pathlib import Path
import sys,struct,math,json,csv,zipfile
from collections import Counter
D=Path(__file__).resolve().parent
P6=next(D.parent.glob('p6_native*'));sys.path.insert(0,str(P6))
from compare_maps import Map
def read_events(p):
    groups={}
    for n,c,d,g in struct.iter_unpack('=4I',p.read_bytes()):
        if n==0xffffffff:
            key=c,d,g;assert key not in groups;groups[key]=[]
        else:groups[key].append((n,c,(d,g)))
    return groups
def samples(events,lex):
    result={}
    for key,rows in events.items():
        cells={}
        for n,c,p in rows:
            if c not in cells or (p<cells[c] if lex else p[0]<cells[c][0]):cells[c]=p
        result[key]=cells
    return result
def f32(x):return struct.unpack('=f',struct.pack('=f',x))[0]
def fl(x):return struct.unpack('=f',struct.pack('=I',x))[0]
def bits(x):return struct.unpack('=I',struct.pack('=f',x))[0]
def finish(maps):
    groups={}
    for (_,seg,chan),cells in maps.items():
        group=groups.setdefault((chan-4,seg),{})
        for c,p in cells.items():
            if c not in group or p[0]<group[c][0]:group[c]=p
    out={};direct=set()
    for group,plane in groups.items():
        for c in plane:direct.add((*group,*divmod(c,24)))
        for c in range(576):
            x,y=divmod(c,24)
            if c not in plane:
                near=[plane[a*24+b] for a in range(max(0,x-1),min(24,x+2)) for b in range(max(0,y-1),min(24,y+2)) if a*24+b in plane]
                if len(near)>=3:
                    sums=[0.,0.]
                    for v in near:sums=[f32(z+fl(u)) for z,u in zip(sums,v)]
                    p=tuple(bits(z/len(near)) for z in sums)
                else:
                    slope=f32(y/x) if x and y else (1e12 if not x else 1e-12)
                    a,b=(math.floor(f32(y/slope)+.5),y-1) if slope>=1 else (x-1,math.floor(f32(x*slope)+.5))
                    i=max(0,a)*24+max(0,b);p=plane.get(i,(0,0));assert i in plane or i==0
                plane[c]=p
            out[(*group,x,y)]=plane[c]
    return out,direct
rows=[];summary={}
for case in 'CD':
    p=D/'scratch'/case;s,f=[read_events(p/(k+'-events.bin')) for k in ('stock','fixed')]
    assert list(s)==list(f)
    ss,fs,cf=samples(s,False),samples(f,True),samples(s,True)
    out,raw=finish(ss);ref,raw2=finish(fs);counter,_=finish(cf);assert raw==raw2
    for saved,arm in [(out,'stock'),(ref,'ref')]:
        native=Map(P6/'runs/qualification'/case/arm/'wire_map.bin')
        assert native.dims==[1,1,2,2,24,24]
        assert [a+(b<<32) for a,b in (saved[k] for k in sorted(saved))]==native.costs
    obs=Counter();example=None
    for key in s:
        sn={n:(c,pair) for n,c,pair in s[key]};fn={n:(c,pair) for n,c,pair in f[key]}
        assert sn.keys()>=fn.keys()
        obs['stock_events']+=len(s[key]);obs['fixed_events']+=len(f[key])
        for n,(cell,pair) in fn.items():
            c,other=sn[n];assert c==cell
            if other!=pair:
                obs['different_same_ipin']+=1;obs['equal_delay_same_ipin']+=other[0]==pair[0]
                if example is None:example=dict(source=key[0],ipin=n,cell=cell,stock=other,fixed=pair)
        assert ss[key].keys()==fs[key].keys()
        for c,v in ss[key].items():
            w=fs[key][c]
            if v!=w:
                obs['different_sample_cells']+=1
                obs['sample_equal_delay']+=v[0]==w[0]
                obs['stock_lex_matches_fixed']+=cf[key][c]==w
    for coord,a in out.items():
        b=ref[coord]
        if a!=b:
            rows.append(dict(case=case,coord='/'.join(map(str,(0,0,*coord))),origin='measured cell' if coord in raw else 'native fill',stock_cong_bits=a[1],fixed_cong_bits=b[1],delay_bits=a[0],stock_ipins_lex_cong_bits=counter[coord][1],stock_ipins_lex_matches_fixed=counter[coord]==b))
    summary[case]=dict(**obs,source_order=list(s),first_same_ipin_example=example,final_different=sum(out[k]!=ref[k] for k in out),direct_different=sum(out[k]!=ref[k] for k in raw),counterfactual_all_map_mismatches=sum(counter[k]!=ref[k] for k in out))
with (D/'p6_cell_lineage.csv').open('w') as fp:
    w=csv.DictWriter(fp,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
(D/'trace_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
with zipfile.ZipFile(D/'cpu_diagnostic.zip','w',zipfile.ZIP_DEFLATED) as z:
    for case in 'CD':
        for n in ('stock-events.bin','fixed-events.bin','binding.json','process.log','readback/process.log','readback/receipt.json','readback/invocation.json'):
            z.write(D/'scratch'/case/n,case+'/'+n)
