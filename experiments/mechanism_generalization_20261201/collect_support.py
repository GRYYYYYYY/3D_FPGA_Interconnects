"""Join new native CPU controls only after matching maps, inputs, backend and independent FULL/STA."""
import json
import re
import statistics
import zipfile
from evidence import HERE, digest, read, write_table
from reread import ensure

def collect():
    base=HERE/'runs/cpu-pairs-01'
    result=HERE/'results';result.mkdir(exist_ok=True)
    phase=[]
    pairs=[]
    for case in ('density3','density12'):
        assert read(base/case/'complete.json')['paired_blocks']==5
        for rep in range(5):
            group={}
            for arm in ('B1','B2'):
                path=base/case/str(rep)/arm
                r=read(path/'receipt.json')
                inv=read(path/'invocation.json')
                if 'LA_CHECK_MAPPING' in inv['environment'] or 'LA_SAMPLE_OUTPUT' in inv['environment']:
                    raise ValueError('capture in formal CPU comparison')
                rr=ensure(path)
                fields={k:float(v) for line in r['metrics'] for k,v in re.findall(r'(\w+)=([\d.]+)',line)}
                seconds=int(next(line.split()[1] for line in r['metrics'] if line.startswith('V3_COMPUTE_NS')))/1e9
                phase.append(dict(case=case,rep=rep,arm=arm,construction_s=seconds,process_s=r['process_ns']/1e9,
                                  **{k:fields[k] for k in ('csr_s','index_s','source_map_s','result_alloc_init_s','count_s','resident_s','merge_s','group_write_fill_s','post_wire_s')},
                                  peak_rss_kib=r['peak_host_rss_kib'],cpd_ns=rr['cpd'],wirelength=rr['wirelength'],native_map=r['map'],
                                  independent_full=rr['full'],host=r['host'],binary=r['binary'],backend=r['backend']))
                group[arm]=(phase[-1],r['cpus'])
            a,b=[group[k] for k in ('B1','B2')]
            assert a[1]==b[1] and all(a[0][k]==b[0][k] for k in ('host','binary','backend','native_map','cpd_ns','wirelength'))
            c,g=[r[0]['construction_s'] for r in (a,b)]
            pairs.append(dict(case=case,rep=rep,compact_s=c,geometric_s=g,compact_over_geometry=c/g))
    write_table(result/'cpu_phases.csv',phase)
    write_table(result/'cpu_pairs.csv',pairs)
    for c in ('density3','density12'):
        v=[r['compact_over_geometry'] for r in pairs if r['case']==c]
        print(c,statistics.mean(v),statistics.stdev(v),min(v),max(v))
    with zipfile.ZipFile(result/'cpu_raw_records.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted((HERE/'runs').rglob('*')):
            if p.parts[len((HERE/'runs').parts)].startswith('cpu') and p.is_file() and p.name in ('runtime.json','binding.json','complete.json','invocation.json','receipt.json','process.log'):
                z.write(p,p.relative_to(HERE/'runs'))
if __name__=='__main__':collect()
