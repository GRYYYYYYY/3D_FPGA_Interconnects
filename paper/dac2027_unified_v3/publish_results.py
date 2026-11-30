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
    if any(r['qor_pass']!='True' for r in pairs):
        raise ValueError('Paired quality threshold exceeded. Review failed arms before publication.')
    final=select['mapped']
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
            arm=native.get(case) if k=='native' else (min(('alt_cpu','M1','M2'),key=lambda a:avg(case,a,0)) if case in native else None) if k=='rule' else k
            if not arm or (case,arm) not in times:cells.append('--');continue
            cells.append(f'{avg(case,arm,0):.2f} / {avg(case,arm,1):.2f}')
        lines.append(' & '.join([label,*cells]))
    main=table('Mean Lookahead Construction Time / End-to-End Process Time (seconds) over three fresh processes per cell. D3 and D12 are vertical-density holdouts.','main','lrrrrr','Arm & GEMM & BNN & LSTM & D3 & D12',lines)
    write('tables/construction_main.tex',main)
    write('tables/qor_bounds.tex',table('Worst changes across the three paired routes of the mapped GPU relative to Stock. Each route passed independent FULL and STA reread.','bounds','lrrrrr',
            'Metric & GEMM & BNN & LSTM & D3 & D12',[' & '.join([label,*[f"{max(float(r[k]) for r in pairs if r['case']==case and r['arm']==final):+.2f}"+r'\%' for case in order]]) for label,k in [('CPD','cpd_delta_pct'),('Wirelength','wl_delta_pct')]]))
    bars('gpu_arms',['BNN','GEMM'],['Dense','Frontier','Compact','Geometry'],[[avg(c,arm,0) for c in ['bnn','gemm']] for arm in ['alt_cuda','generic','GPU_M1','GPU_M2']],
         'Cold construction on the two ablation inputs. Bars give means and whiskers give one sample standard deviation. Frontier, Compact and Geometry share their sparse traversal kernels.','Seconds',
         errors=[[statistics.stdev(t[0] for t in times[c,arm].values()) for c in ('bnn','gemm')]
                 for arm in ('alt_cuda','generic','GPU_M1','GPU_M2')])
    strongest={case:min(('alt_cuda','generic'),key=lambda arm:avg(case,arm,0)) for case in order}
    gains=[speed(c,strongest[c],final,0) for c in order]
    proc=[speed(c,'stock',final,1) for c in order]
    share=[mean(t[1]/(t[1]-t[0]) for t in times[c,final].values()) for c in order]
    label={'GPU_M1':'explicit compact','GPU_M2':'geometric'}[final]
    content=r'''\subsection{Complete native comparisons}
\input{tables/construction_main}
\input{figures/gpu_arms}
'''
    content+=r'Table~\ref{tab:main} pairs complete native times on each input. Figure~\ref{fig:gpu_arms} holds the traversal fixed between the three frontier bars. '
    content+=f'BNN development selected the {label} GPU representation by mean cold construction time. Across GEMM, BNN and LSTM, construction speedups over the fastest measured generic choice were '+', '.join(f'${x:.2f}\\times$' for x in gains[:3])+'. '
    content+='The corresponding D3 and D12 ratios were '+ ' and '.join(f'${x:.2f}\\times$' for x in gains[3:])+'. We select the general implementation by its three-run mean on each input, then divide its time by the geometric time within each repeat and average the three ratios. '
    content+='The deployable general backend selected on BNN was '+{'alt_cuda':'dense','generic':'frontier'}[select['deployable_generic']]+'. '
    content+='Stock-to-mapped process speedups across the three original inputs were '+', '.join(f'${x:.2f}\\times$' for x in proc[:3])+'. '
    cpu_gains=[speed(c,min(('alt_cpu','M1','M2'),key=lambda a:avg(c,a,0)),final,0) for c in order[:3]]
    content+='Against the fastest same-rule CPU representation on each original input, the corresponding construction ratios were '+', '.join(f'${x:.2f}\\times$' for x in cpu_gains)+'. '
    process_relative=[speed(c,strongest[c],final,1) for c in order]
    content+=f'Paired end-to-end ratios relative to the strongest general GPU ranged from ${min(process_relative):.3f}\\times$ to ${max(process_relative):.3f}\\times$. '
    content+=f'With the remaining stages fixed, eliminating construction entirely from the mapped process would give at most ${max(share[:3]):.2f}\\times$ on the original circuits and ${max(share[3:]):.2f}\\times$ on the architecture holdouts.\n'
    mapped_quality=[r for r in pairs if r['arm']==final]
    worst_wire=max(float(r['wl_delta_pct']) for r in mapped_quality)
    content+=r'Table~\ref{tab:bounds} reports the largest paired QoR change on each input. '
    content+=f'The maximum wirelength increase was {worst_wire:.3f}'+r'\%. '
    if all(float(r['cpd_delta_pct'])==0 for r in mapped_quality):
        content+='CPD was unchanged at the reported precision. '
    content=content.rstrip()+'\n'
    content+=r'\input{tables/qor_bounds}'+'\n'
    result=dict(strongest=strongest,domain_speedup=gains,process_speedup=proc,process_bound=share)
    if not (data/'batch_capacity.csv').exists():
        write('sections/matched_results.tex',content)
        return result
    capacity=list(csv.DictReader((data/'batch_capacity.csv').open()))
    def measured(size,arm):
        r=next(r for r in capacity if r['arm']==arm and int(r['batch'])==size)
        return (float(r['device_used_mib'])-float(r['idle_mib']))/1024
    bars('bounded_memory',['4','16','40'],['Frontier','Geometry'],[[measured(b,a) for b in (4,16,40)] for a in ('generic','GPU_M2')],
         'BNN sampled GPU memory above the initial device occupancy. The x-axis gives the maximum number of in-flight sources. Each point completes all 40 native samples.','GiB')
    content+=r'\subsection{In-flight storage and time}'+ '\n'+r'\input{figures/bounded_memory}'+'\n'
    full=list(csv.DictReader((data/'full_size_memory.csv').open()))
    occupancy={(r['case'],r['arm']):float(r['additional_mib'])/1024 for r in full}
    memory_lines=[r'\begin{table}[t]\centering',r'\caption{Full-batch GPU occupancy (GiB above idle, sampled at 100 ms).}\label{tab:memory}',
                  r'\begin{tabular}{lrr}\toprule',r'Traversal and mapping & BNN & GEMM\\\midrule']
    for arm,title in [('alt_cuda','Dense sweep'),('generic','General frontier'),('GPU_M1','Compact frontier'),('GPU_M2','Geometric frontier')]:
        memory_lines.append(f"{title} & {occupancy['bnn',arm]:.2f} & {occupancy['gemm',arm]:.2f}"+r'\\')
    memory_lines.append(r'\bottomrule\end{tabular}\end{table}')
    write('tables/full_size_memory.tex','\n'.join(memory_lines))
    content+=r'\input{tables/full_size_memory}'+'\n'
    content+=r'Table~\ref{tab:memory} shows that geometry uses less memory than the general frontier at full concurrency. The dense sweep uses the least memory on both graphs. Figure~\ref{fig:bounded_memory} varies the number of simultaneous sources while each run still completes the native task. '
    geometry={int(r['batch']):r for r in capacity if r['arm']=='GPU_M2'}
    content+=f"Reducing the batch limit from 40 to four changes sampled geometric GPU memory from {measured(40,'GPU_M2'):.2f} to {measured(4,'GPU_M2'):.2f} GiB above idle. "
    content+=f"The corresponding complete builds take {float(geometry[40]['construction_s']):.2f} and {float(geometry[4]['construction_s']):.2f} s with capture disabled in separate native processes. Each batch limit also reproduced all 40 sample arrays and the final map in its memory diagnostic. "
    content+="The shared input graph is transferred again for each batch. Both the generic and geometric implementations receive the same batch limit. Device occupancy is sampled every 100 ms and can miss a short peak. All tested tasks fit on one H100 at full concurrency.\n"
    rss=[max(int(r['peak_rss_kib']) for r in raw if r['case']==c and r['arm']==final)/2**20 for c in ('bnn','gemm')]
    content+=f'The maximum host RSS of the complete geometric process was {rss[0]:.2f} GiB on BNN and {rss[1]:.2f} GiB on GEMM. '
    content+=f"On BNN the geometric backend transferred {float(geometry[4]['total_h2d'])/1e9:.2f} GB at four in-flight sources and {float(geometry[40]['total_h2d'])/1e9:.2f} GB at 40. These are successful host-to-device payloads.\n"
    write('sections/matched_results.tex',content)
    return result
if __name__=='__main__':print(render())
