"""Paired time saved at each completed request prefix, including real idle intervals."""
import csv
from pathlib import Path
from statistics import median
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
with (D/'per_request.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==720
t={(r['profile'],int(r['block']),r['mode'],int(r['id'])):float(r['finish_s']) for r in rows if r['arm']=='M2'}
fig,axes=plt.subplots(2,2,figsize=(8.3,5.5),sharex=True,sharey=True,layout='constrained')
for ax,(p,label) in zip(axes.flat,[('replay','P5 timed replay'),('sweep','IPIN sweep order'),('burst1','Synthetic burst, one client'),('burst2','Synthetic burst, two clients')]):
    for m,color,marker in [('B','#295fa4','o'),('C','#ac5419','s')]:
        vals=[]
        for k in range(1,7):
            elapsed=lambda b,mode:max(t[p,b,mode,i] for i in range(1,k+1))
            vals.append([elapsed(b,'A')-elapsed(b,m) for b in range(5)])
        xx=range(1,7)
        ax.fill_between(xx,[min(v) for v in vals],[max(v) for v in vals],alpha=.09,color=color,linewidth=0)
        ax.plot(xx,[median(v) for v in vals],color=color,marker=marker,ms=3.5,label='A − '+m)
    ax.axhline(0,color='#505050',lw=.7);ax.grid(axis='y',alpha=.18)
    ax.set_title(label,loc='left',fontsize=11);ax.set_xticks(range(1,7))
    ax.spines[['top','right']].set_visible(False)
axes[0,0].legend(frameon=False);fig.supxlabel('First k requests completed');fig.supylabel('Cold minus persistent completion time (s)')
fig.savefig(D/'amortization.png',dpi=175)
