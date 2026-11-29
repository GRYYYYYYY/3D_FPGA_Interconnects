"""Build manuscript tables and figures from frozen raw CSV and selection data."""
import csv,json,statistics
from collections import defaultdict
from construction_figures import here,data,bars,write,names
def load(p):return json.loads((data/p).read_text())
def mean(a):return statistics.mean(a)
order=['gemm','bnn','lstm','density3','density12']
def render():
    raw=list(csv.DictReader((data/'formal_raw.csv').open()))
    pairs=list(csv.DictReader((data/'formal_paired.csv').open()))
    select=load('selection.json')
    final=select['mapped'];cpu=select['rule_cpu']
    times=defaultdict(dict)
    for r in raw:
        if r['route_readback']!='True':raise ValueError('unqualified readback')
        k=(r['case'],r['arm']); times[k][int(r['repeat'])]=tuple(map(float,[r['construction_s'],r['process_s']]))
    def avg(case,arm,j):
        return mean(times[case,arm][i][j] for i in range(3))
    def speed(case,a,b,j):
        return mean(times[case,a][i][j]/times[case,b][i][j] for i in range(3))
    def table(caption,label,cols,header,lines):
        return '\n'.join([r'\begin{table*}[t]\centering',r'\caption{'+caption+r'}\label{tab:'+label+'}',
                      r'\begin{tabular}{'+cols+r'}\toprule',header+r'\\\midrule',*[x+r'\\' for x in lines],
                      r'\bottomrule\end{tabular}\end{table*}'])
    native=load('BASELINE_MANIFEST.json')['native_arm']
    opts=[('Stock','stock'),('Native CPU','native'),('Rule CPU','rule'),('Dense GPU','alt_cuda'),
          ('Frontier GPU','generic'),('Mapped GPU',final)]
    lines=[]
    for label,k in opts:
        cells=[]
        for case in order:
            arm=native.get(case) if k=='native' else cpu if k=='rule' else k
            if not arm or (case,arm) not in times:cells.append('--');continue
            cells.append(f'{avg(case,arm,0):.2f} / {avg(case,arm,1):.2f}')
        lines.append(' & '.join([label,*cells]))
    main=table('Mean native construction / process seconds over three fresh processes per cell. D3 and D12 are vertical-density holdouts.','main','lrrrrr','Arm & GEMM & BNN & LSTM & D3 & D12',lines)
    write('tables/construction_main.tex',main)
    write('tables/qor_bounds.tex',table('Worst changes across the three paired routes of the mapped GPU relative to Stock. Each route passed independent FULL and STA reread.','bounds','lrrrrr',
            'Metric & GEMM & BNN & LSTM & D3 & D12',[' & '.join([label,*[f"{max(float(r[k]) for r in pairs if r['case']==case and r['arm']==final):+.2f}"+r'\%' for case in order]]) for label,k in [('CPD','cpd_delta_pct'),('Wirelength','wl_delta_pct')]]))
    bars('gpu_arms',['BNN','GEMM'],['Dense','Frontier','Compact','Geometry'],[[avg(c,arm,0) for c in ['bnn','gemm']] for arm in ['alt_cuda','generic','GPU_M1','GPU_M2']],
         'Cold construction on the two ablation inputs. Frontier, Compact and Geometry use identical sparse traversal kernels.','Seconds')
    strongest={case:min(('alt_cuda','generic'),key=lambda arm:avg(case,arm,0)) for case in order}
    gains=[speed(c,strongest[c],final,0) for c in order]
    proc=[speed(c,'stock',final,1) for c in order]
    share=[mean(t[1]/(t[1]-t[0]) for t in times[c,final].values()) for c in order]
    label={'GPU_M1':'explicit compact','GPU_M2':'geometric'}[final]
    content=r'''\subsection{Complete native comparisons}
\input{tables/construction_main}
\input{figures/gpu_arms}
'''
    content+=f'BNN development selected the {label} GPU representation by mean cold construction time. Across GEMM, BNN and LSTM, construction speedups over the fastest measured generic choice were '+', '.join(f'${x:.2f}\\times$' for x in gains[:3])+'. '
    content+='The corresponding D3 and D12 ratios were '+ ' and '.join(f'${x:.2f}\\times$' for x in gains[3:])+'. The denominator is a per-input conservative comparison bound. '
    content+='The deployable general backend selected on BNN was '+{'alt_cuda':'dense','generic':'frontier'}[select['deployable_generic']]+'. '
    content+='Stock-to-mapped process speedups across the three original inputs were '+', '.join(f'${x:.2f}\\times$' for x in proc[:3])+'. '
    content+=f'With the remaining stages fixed, eliminating construction entirely from the mapped process would give at most ${max(share):.2f}\\times$ additional process speedup across the five inputs.\n'
    content+=r'\input{tables/qor_bounds}'+'\n'
    write('sections/matched_results.tex',content)
    return dict(strongest=strongest,domain_speedup=gains,process_speedup=proc,process_bound=share)
if __name__=='__main__':print(render())
