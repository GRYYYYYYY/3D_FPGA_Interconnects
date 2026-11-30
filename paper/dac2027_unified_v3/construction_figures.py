"""Regenerate numerical TeX figures from the anonymized measurements."""
from pathlib import Path
import csv,json,statistics
here=Path(__file__).resolve().parent
data=here/'data';fig=here/'figures';tables=here/'tables'
names={'bnn':'BNN','gemm':'GEMM','lstm':'LSTM','density3':'D3','density12':'D12'}
def write(name,body): (here/name).write_text(body.strip()+'\n')
def bars(name,labels,groups,values,caption,ylabel,stacked=False,errors=None):
    styles=['blue!65!black','teal!65','orange!75','violet!60','gray!65']
    text=[r'\begin{figure}[t]\centering',r'\begin{tikzpicture}',
          r'\begin{axis}[width=\columnwidth,height=3.55cm,'+('ybar stacked' if stacked else 'ybar')+
          r',bar width='+('12pt' if stacked else '7pt')+r',ymin=0,axis lines*=left,enlarge x limits=.24,'+
          'symbolic x coords={'+','.join(labels)+'},xtick=data,ylabel={'+ylabel+
          r'},tick label style={font=\scriptsize},label style={font=\scriptsize},'+
          r'area legend,legend style={font=\scriptsize,draw=none,at={(0.5,1.04)},anchor=south},legend columns=3]']
    for k,(g,vs) in enumerate(zip(groups,values)):
        coords=' '.join('(%s,%.5f)'%(x,y) for x,y in zip(labels,vs))
        options='fill='+styles[k]+',draw=none'
        if errors is not None:
            coords=' '.join('(%s,%.5f) +- (0,%.5f)'%(x,y,e) for x,y,e in zip(labels,vs,errors[k]))
            options+=',error bars/.cd,y dir=both,y explicit,error bar style={draw=black,thin}'
        text.append(r'\addplot['+options+'] coordinates {'+coords+'};')
        text.append(r'\addlegendentry{'+g+'}')
    text+=[r'\end{axis}\end{tikzpicture}',r'\caption{'+caption+r'}\label{fig:'+name+'}',r'\end{figure}']
    write('figures/'+name+'.tex','\n'.join(text))
def phases():
    path=data/'matched_dense_phases.json'
    matched=path.exists()
    if not matched:
        path=data/'baseline_phases.json'
    raw=json.loads(path.read_text()); cols=[]
    for case in ['gemm','bnn','lstm']:
        r=[[float(x[k]) for k in ('conversion_s','prepare_s','resident_s','build_s')] for x in raw if x['case']==case]
        cols.append([statistics.mean(col) for col in zip(*[v[:3]+[v[3]-sum(v[:3])] for v in r])])
    cohort='in the matched comparison' if matched else 'in the archived profiling cohort'
    bars('cold_phases',['GEMM','BNN','LSTM'],['Convert','Prepare','Search','Other'],list(zip(*cols)),
         f'Original dense GPU construction {cohort}. Each stack averages exclusive intervals computed within individual native invocations. Other includes readback, release, merge and native finalization.','Seconds',True)
if __name__=='__main__':phases()
