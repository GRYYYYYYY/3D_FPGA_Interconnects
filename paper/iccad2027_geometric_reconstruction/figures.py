"""Render the archived block contrasts and configuration means."""
from pathlib import Path
import csv
from statistics import mean
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
def rows(name):
    with (D/'data'/name).open() as f:return list(csv.DictReader(f))
def save(fig,name):
    fig.savefig(D/'figures'/name,bbox_inches='tight',pad_inches=.03,metadata={'Creator':'Matplotlib','CreationDate':None,'ModDate':None})
colors=['#1d6280','#a54623','#427249','#615587']
r=rows('compact_minus_geometry.csv');fig,ax=plt.subplots(figsize=(3.36,1.86))
for j,(key,label) in enumerate(zip(('mapping_s','count_s','h2d_s','search_s'),('Map preparation','Exact count','H2D','Search'))):
    v=[1000*mean(float(x[key]) for x in r if x['case']==c) for c in ('gemm','bnn','lstm','density3','density12')]
    ax.barh([4-i+(1.5-j)*.19 for i in range(5)],v,.18,label=label,color=colors[j])
ax.set_yticks(range(5),['D12','D3','LSTM','BNN','GEMM']);ax.axvline(0,color='black',lw=.65)
ax.set_xlabel('Compact minus Geometric (ms)');ax.legend(loc='upper right',fontsize=6.5,frameon=False,bbox_to_anchor=(1,.67))
save(fig,'stages.pdf')
r=rows('batch_means.csv');fig,axes=plt.subplots(1,2,figsize=(6.8,2.05))
for ax,c in zip(axes,['bnn','gemm']):
    dat=[x for x in r if x['case']==c]
    for j,(arm,label) in enumerate(zip(('B0','B1','B2'),('Dense','Compact','Geometric'))):
        rr=sorted((x for x in dat if x['arm']==arm),key=lambda x:int(x['size']))
        ax.plot([float(x['board_peak_delta_mib'])/1024 for x in rr],[float(x['construction_s']) for x in rr],marker=['^','s','o'][j],ms=4,color=colors[j],lw=.9,ls=[':','--','-'][j],label=label)
    fr=sorted((x for x in dat if x['pareto']=='True'),key=lambda x:float(x['board_peak_delta_mib']))
    ax.scatter([float(x['board_peak_delta_mib'])/1024 for x in fr],[float(x['construction_s']) for x in fr],s=53,facecolors='none',edgecolors='black',lw=.55,zorder=5)
    ax.set_title(c.upper(),loc='left',fontsize=9);ax.grid(alpha=.18);ax.set_xlabel('Sampled peak above baseline (GiB)')
axes[0].set_ylabel('Construction time (s)');axes[1].legend(fontsize=7,frameon=False)
fig.tight_layout(pad=.25);save(fig,'batch.pdf')
r=rows('factorial.csv')
fig,ax=plt.subplots(figsize=(3.36,1.84))
for j,(cohort,backend,label) in enumerate([('cpu01','cpu','Separate CPU'),('worker01','cpu','Worker CPU'),('worker01','gpu','Worker GPU')]):
    rr=[x for x in r if x['cohort']==cohort and x['backend']==backend]
    assert len(rr)==20,(cohort,backend)
    ax.scatter(['ABCD'.index(x['case'])+(j-1)*.22+(int(x['rep'])-2)*.024 for x in rr],[float(x['construction_ratio']) for x in rr],s=10,marker=['s','^','o'][j],color=colors[j],label=label)
ax.axhline(1,color='black',lw=.65); ax.set_xticks(range(4),['A','B','C','D']);ax.set_xlabel('Native COFFE configuration')
ax.set_ylabel('Compact / Geometric');ax.grid(axis='y',alpha=.2);ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,1.24),frameon=False,fontsize=6.5,columnspacing=.9)
save(fig,'factorial.pdf')
