"""Run the authorized two stages serially and record P2 paired evidence before P3 starts."""
import argparse
from statistics import mean, stdev
import subprocess
import sys
from p2_observe import BASE, HERE, read, save, write_table
from evidence import table


def analyze(attempt):
    root = HERE/'runs/cross-arch-resource'/attempt
    assert read(root/'complete.json')['verified_processes'] == 20
    rows = table(root/'cold.csv')
    assert len(rows) == 20
    pairs = []
    for case in ('hecate','l1'):
        for rep in range(5):
            group = {r['arm']: r for r in rows if r['case']==case and int(r['rep'])==rep}
            compact, geometry = group['M1'], group['M2']
            for arm in group:
                record = root/case/str(rep)/arm
                check = read(record/'output_check.json')
                assert check['array_equal'] and check['missing_mask_equal'] and check['map_equal']
                assert read(record/'readback/receipt.json')['full']
            def diff(key):
                return float(compact[key])-float(geometry[key])
            pairs.append(dict(case=case, rep=rep,
                              construction_ratio=float(compact['construction_s'])/float(geometry['construction_s']),
                              process_ratio=float(compact['process_s'])/float(geometry['process_s']),
                              construction_saved_s=diff('construction_s'),mapping_saved_s=diff('index_s')+diff('source_map_s'),
                              counting_saved_s=diff('count_s'),h2d_saved_s=diff('h2d_s'),search_saved_s=diff('search_s')))
    write_table(root/'paired.csv',pairs)
    summary=[]
    for case in ('hecate','l1'):
        cohort=[p for p in pairs if p['case']==case]
        stats={k:mean(p[k] for p in cohort) for k in cohort[0] if k not in ('case','rep')}
        summary.append(dict(case=case,**stats,sd=stdev(p['construction_ratio'] for p in cohort),
                            geometry_wins=sum(p['construction_ratio']>1 for p in cohort)))
    write_table(root/'summary.csv',summary)
    for row in summary:
        print(row,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('attempt')
    args=parser.parse_args()
    p2='p2-'+args.attempt
    p3='p3-'+args.attempt
    for trial in (p2,p3):
        if (HERE/'runs/cross-arch-resource'/trial).exists():
            raise FileExistsError(trial)
    subprocess.run([sys.executable,'-B',BASE/'p2_observe.py',p2],check=True)
    analyze(p2)
    subprocess.run([sys.executable,'-B',BASE/'p3_batches.py',p3,'--dense'],check=True)
