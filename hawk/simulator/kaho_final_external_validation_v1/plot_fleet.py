import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
rows=list(csv.DictReader((P/'summary.csv').open()))
plt.rcParams.update({'font.family':'serif','font.size':8,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(7.1,2.7),layout='constrained')
for i,(arm,label,mark,color,style) in enumerate([('A','Static','o','#005588','-'),('F','Field only','s','#bd5100','--'),('G','Joint KAHO','^','#005588',':'),('greedy','Joint greedy','D','#bd5100','-.'),('CBBA','Adapted CBBA','v','#333333','--')]):
    g=[r for r in rows if r['arm']==arm];x=[int(r['physical']) for r in g];y=[int(r['success'])/800 for r in g];lo=[float(r['lcb105']) for r in g]
    ax.plot(x,y,marker=mark,markerfacecolor='white',markersize=4,color=color,ls=style,label=label)
    ax.vlines(x,lo,y,color=color,lw=.55,alpha=.55)
ax.axhline(.95,color='black',ls=':',lw=.8);ax.set(xlabel='Physical UAVs',ylabel='Mission completion probability',xticks=range(2,17,2),ylim=(-.02,1.04))
ax.legend(ncol=3,fontsize=7,frameon=False,loc='lower left');ax.grid(axis='y',alpha=.2)
fig.savefig(P/'fleet_reliability.pdf');fig.savefig(P/'fleet_reliability.png',dpi=600)
